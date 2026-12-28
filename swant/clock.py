"""Check of station clock errors from ambient-noise cross-correlations (swant clock; after swant cc).

A clock error delta_t_i at station i shifts every correlation involving i by Delta_ij = delta_t_i - delta_t_j:
the causal arrival (positive lag, energy travelling from station 1 to station 2) moves later by Delta_ij and
the acausal arrival moves earlier in reversed lag by Delta_ij.  A common shift of the whole array cannot be seen,
so the results are relative to the array median.

The method combines two established approaches (both strictly read-only; no correlations are modified):
  1. Time-lapse shifts relative to the full-stack reference correlation (RCF; Hable et al. 2018, Sec. 3.2-3.3,
     eqs. 2-5): for each time window, the shift maximizing Pearson CC against the RCF measures temporal drift
     or jumps, keeping windows with SNR >= SNR_RCF and CC >= RCF_CC_RATIO * CC_av, and inverting with CC^2 weights.
     Because the RCF shares the same directional illumination as each window, stationary uneven noise cancels out.
  2. Causal-acausal time symmetry on the aligned stack (Weemstra et al. 2021, Sec. 5-7, eqs. 5, 12-13, 16-17;
     Naranjo et al. 2024, OCloC, Sec. 2.2-2.6): pairs at least DIST_WL wavelengths apart with two-sided SNR >=
     SNR_SYM yield t_app^+ + t_app^- = 2 (delta_t_i - delta_t_j), inverted iteratively from coarse to fine bands
     with distance weights to reduce the bias of non-uniform noise illumination.

When no daily files are present (e.g. correlations read from external files), only step 2 is run on stack.h5.
Both Rayleigh (ZZ) and Love (TT, stored in ccf) two-sided correlations are supported.

Flagging uses SIGMA_MULT (3 sigma) together with the quarter period T_q = 1 / (4 f_max) of the upper correlation
frequency: in symmetric stacking of equal-amplitude branches, a shift beyond T_q flips the sign of cos(2 pi f tau).

Results in OUTPUT/5_clock/data (the figure in OUTPUT/5_clock/figures):
  clocks.csv    one row per station and time window: window, start_day, end_day, mid_day, offset_s, error_s,
                var_s, var_error_s, n_pairs
  stations.csv  one row per station: station, lon, lat, mean_offset_s, mean_error_s, max_abs_offset_s,
                drift_range_s, drift_start_day, drift_end_day, n_pairs, check
  bands.csv     the frequency bands used, window length, pass share and residual rms
"""

import os

import h5py
import numpy as np
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.signal import butter, hilbert, sosfiltfilt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from . import config as C
from . import resources
from .step import Step, data_dir, need
from .steps import STEPS

FOLDER = STEPS["clock"].folder
DIST_WL = 1.5  # minimum separation in wavelengths (Weemstra et al. 2021, Sec. 5 & 8)
SNR_SYM = 5.0  # minimum causal and acausal SNR for symmetry (Weemstra et al. 2021, Sec. 8-9)
SNR_RCF = 3.0  # minimum branch SNR for window-to-RCF cross-correlation (Hable et al. 2018, Sec. 3.2)
RCF_CC_RATIO = 0.85  # keep windows with CC >= 0.85 * pair mean CC (Hable et al. 2018, Sec. 3.3)
SIGMA_MULT = 3.0  # 3-sigma significance threshold (standard Gaussian / disp_qc.py)
MIN_PASS_SHARE = 0.5  # warn when fewer than half of distance-eligible pairs pass two-sided SNR
WINDOW_CANDIDATES = (1, 3, 5, 10, 15, 30)  # days, smallest giving >= MIN_PASS_SHARE pass rate
UPSAMPLE_COARSE = 4
UPSAMPLE_FINE = 10
MAX_BAND_SAMPLE = 400  # pairs inspected when selecting the frequency band


def shift_ccf(ccf, fs, delta_s):
    """Shift two-sided CCF(s) along the lag axis by delta_s seconds via Fourier phase shift."""
    arr = np.asarray(ccf, dtype=np.float64)
    d = np.asarray(delta_s, dtype=np.float64)
    nlag = arr.shape[-1]
    max_shift = float(np.max(np.abs(d))) if d.size else 0.0
    if max_shift == 0.0:
        return arr.copy()
    pad = max(64, int(np.ceil(4.0 * max_shift * fs)))
    nfft = next_fast_len(nlag + pad)
    freqs = rfftfreq(nfft, d=1.0 / fs)
    spec = rfft(arr, n=nfft, axis=-1)
    phase = np.exp(-2j * np.pi * freqs * d[..., None])
    return irfft(spec * phase, n=nfft, axis=-1)[..., :nlag]


def bandpass_ccf(ccf, fs, f_lo, f_hi, order=4):
    """Zero-phase Butterworth bandpass filter with 5 % cosine edge taper along the last axis."""
    arr = np.asarray(ccf, dtype=np.float64)
    sos = butter(order, [f_lo, f_hi], btype="bandpass", fs=fs, output="sos")
    nlag = arr.shape[-1]
    tl = max(2, int(0.05 * nlag))
    taper = np.ones(nlag, dtype=np.float64)
    ramp = 0.5 * (1.0 - np.cos(np.pi * np.arange(tl) / tl))
    taper[:tl] = ramp
    taper[-tl:] = ramp[::-1]
    return sosfiltfilt(sos, arr * taper, axis=-1)


def _parabolic_refine(y, idx):
    """Parabolic sub-sample peak index around integer index idx."""
    if idx <= 0 or idx >= len(y) - 1:
        return float(idx)
    y0, y1, y2 = float(y[idx - 1]), float(y[idx]), float(y[idx + 1])
    den = y0 - 2.0 * y1 + y2
    if den >= 0.0:
        return float(idx)
    return float(idx) + 0.5 * (y0 - y2) / den


def _extract_interp(y, t0, fs, t_query):
    """Linearly interpolate 1-D signal y sampled at t0 + k/fs onto t_query."""
    pos = (t_query - t0) * fs
    return np.interp(pos, np.arange(len(y), dtype=np.float64), y, left=0.0, right=0.0)


def _branch_snrs(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=None):
    """Compute causal and acausal SNRs and distance-eligibility mask for a filtered CCF array."""
    npair, nlag = ccf_filt.shape
    lags = np.linspace(-maxlag, maxlag, nlag)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    v_ref = 0.5 * (v_slow + v_fast)
    fc = 0.5 * (f_lo + f_hi)
    tc = 1.0 / fc
    elig = dist_km >= DIST_WL * (v_ref / fc)
    ap = np.zeros(npair, dtype=np.float64) if apriori is None else np.asarray(apriori, dtype=np.float64)
    snr_pos = np.zeros(npair, dtype=np.float64)
    snr_neg = np.zeros(npair, dtype=np.float64)
    for q in np.flatnonzero(elig):
        r = dist_km[q]
        dap = ap[q]
        t1 = r / v_fast
        t2 = max(r / v_slow, t1 + tc)
        if t2 + abs(dap) >= maxlag - 0.5 * tc:
            elig[q] = False
            continue
        y = ccf_filt[q]
        pos_m = (lags >= t1 + dap) & (lags <= t2 + dap)
        neg_m = (lags >= -t2 + dap) & (lags <= -t1 + dap)
        n_start = min(t2 + 2.0 / f_lo, 0.85 * maxlag)
        np_m = (lags > n_start + dap) & (lags < 0.95 * maxlag)
        nn_m = (lags < -n_start + dap) & (lags > -0.95 * maxlag)
        if pos_m.sum() < 3 or neg_m.sum() < 3 or np_m.sum() < 10 or nn_m.sum() < 10:
            elig[q] = False
            continue
        snr_pos[q] = float(np.max(np.abs(y[pos_m])) / (np.sqrt(np.mean(y[np_m] ** 2)) + 1e-30))
        snr_neg[q] = float(np.max(np.abs(y[neg_m])) / (np.sqrt(np.mean(y[nn_m] ** 2)) + 1e-30))
    return snr_pos, snr_neg, elig


def choose_bands(stack_ccf, dist_km, fs, maxlag, fmin, fmax, vel_range):
    """Select one or two frequency bands (coarse -> fine) maximizing two-sided SNR on stack_ccf."""
    v_ref = 0.5 * (float(vel_range[0]) + float(vel_range[1]))
    f_top = min(float(fmax), 0.4 * float(fs))
    r75 = float(np.percentile(dist_km, 75))
    f_geom = max(float(fmin), DIST_WL * v_ref / max(r75, 1e-6))
    if f_geom >= f_top:
        return [(max(float(fmin), 0.5 * f_top), f_top)]

    if f_top / f_geom >= 2.0:
        starts = np.geomspace(f_geom, 0.5 * f_top, 5)
        candidates = [(float(f0), float(2.0 * f0)) for f0 in starts]
    else:
        candidates = [(float(f_geom), float(f_top))]

    if len(dist_km) > MAX_BAND_SAMPLE:
        sel = np.linspace(0, len(dist_km) - 1, MAX_BAND_SAMPLE, dtype=int)
        sub_ccf, sub_d = stack_ccf[sel], dist_km[sel]
    else:
        sub_ccf, sub_d = stack_ccf, dist_km

    best_score = (-1.0, -1.0)
    best_band = candidates[0]
    for f_lo, f_hi in candidates:
        filt = bandpass_ccf(sub_ccf, fs, f_lo, f_hi)
        sp, sn, elig = _branch_snrs(filt, sub_d, fs, maxlag, f_lo, f_hi, vel_range)
        n_el = int(elig.sum())
        if n_el == 0:
            continue
        pass_rate = float(np.sum(elig & (sp >= SNR_SYM) & (sn >= SNR_SYM)) / n_el)
        med_snr = float(np.median(np.minimum(sp[elig], sn[elig])))
        score = (pass_rate, med_snr)
        if score > best_score:
            best_score = score
            best_band = (f_lo, f_hi)

    f_lo, f_hi = best_band
    coarse_lo = max(float(fmin), 0.5 * f_lo)
    coarse_hi = f_lo
    if coarse_hi > 1.2 * coarse_lo:
        fc_c = 0.5 * (coarse_lo + coarse_hi)
        if np.mean(dist_km >= DIST_WL * (v_ref / fc_c)) >= 0.2:
            return [(coarse_lo, coarse_hi), best_band]
    return [best_band]


def _make_window_stack(day_files, d0, d1, npair, nlag):
    """Segment-weighted linear stack over day files [d0, d1), streaming one day at a time."""
    num = np.zeros((npair, nlag), dtype=np.float64)
    ws = np.zeros(npair, dtype=np.float64)
    for path in day_files[d0:d1]:
        with h5py.File(path, "r") as h:
            pidx = h["pair"][:]
            ccf = h["ccf"][:].astype(np.float64)
            cnt = h["count"][:].astype(np.float64)
        for s in range(ccf.shape[0]):
            num[pidx] += ccf[s] * cnt[s, :, None]
            ws[pidx] += cnt[s]
    out = np.zeros_like(num)
    nz = ws > 0
    out[nz] = num[nz] / ws[nz, None]
    return out, ws


def partition_days(n_days, win_days):
    """Partition n_days into consecutive [d0, d1) ranges of length win_days, merging a short tail."""
    if win_days >= n_days or n_days < 2:
        return [(0, n_days)]
    edges = [(d0, min(n_days, d0 + win_days)) for d0 in range(0, n_days, win_days)]
    if len(edges) > 1 and (edges[-1][1] - edges[-1][0]) < max(1, win_days // 2):
        edges[-2] = (edges[-2][0], edges[-1][1])
        edges.pop()
    return edges


def choose_window_days(day_files, dist_km, fs, maxlag, npair, nlag, fine_band, vel_range):
    """Smallest candidate window length giving >= MIN_PASS_SHARE two-sided SNR pass rate."""
    n_days = len(day_files)
    if n_days < 2:
        return n_days
    f_lo, f_hi = fine_band
    cands = [w for w in WINDOW_CANDIDATES if w <= max(1, n_days // 2)]
    if not cands:
        return 1
    for w in cands:
        starts = [0] if w >= n_days else sorted({0, (n_days - w) // 2, n_days - w})
        rates = []
        for d0 in starts:
            cw, _ = _make_window_stack(day_files, d0, d0 + w, npair, nlag)
            filt = bandpass_ccf(cw, fs, f_lo, f_hi)
            sp, sn, elig = _branch_snrs(filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range)
            if elig.any():
                rates.append(float(np.sum(elig & (sp >= SNR_SYM) & (sn >= SNR_SYM)) / elig.sum()))
        if rates and float(np.mean(rates)) >= MIN_PASS_SHARE:
            return w
    return cands[-1]


def measure_symmetry(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=None, upsample=UPSAMPLE_FINE):
    """Measure t_app^+ + t_app^- = 2 * (dt_i - dt_j) via causal-acausal time symmetry.

    Follows Weemstra et al. (2021, Sec. 5, Fig. 5) and Naranjo et al. (2024, OCloC TIMING_ERR_INV.F90).
    """
    npair, nlag = ccf_filt.shape
    lags = np.linspace(-maxlag, maxlag, nlag)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    fc = 0.5 * (f_lo + f_hi)
    tc = 1.0 / fc
    ap = np.zeros(npair, dtype=np.float64) if apriori is None else np.asarray(apriori, dtype=np.float64)

    sp, sn, elig = _branch_snrs(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=ap)
    d = np.full(npair, np.nan, dtype=np.float64)
    cc_sym = np.full(npair, np.nan, dtype=np.float64)
    ok = np.zeros(npair, dtype=bool)

    dt_fine = 1.0 / (fs * upsample)
    half_win = 0.5 * tc
    max_l = 0.5 * tc
    half_n_win = max(4, int(round(half_win / dt_fine)))
    n_win = 2 * half_n_win + 1
    n_shift = max(2, int(round(max_l / dt_fine)))
    n_half = n_shift // 2
    ext_n = n_win + 2 * n_shift
    ext_t = (np.arange(ext_n) - (half_n_win + n_shift)) * dt_fine

    good_snr = elig & (sp >= SNR_SYM) & (sn >= SNR_SYM)
    for q in np.flatnonzero(good_snr):
        r = dist_km[q]
        dap = ap[q]
        y = ccf_filt[q]
        t1 = r / v_fast
        t2 = max(r / v_slow, t1 + tc)
        env = np.abs(hilbert(y))
        if sp[q] >= sn[q]:
            idx = np.flatnonzero((lags >= t1 + dap) & (lags <= t2 + dap))
            t_est = _parabolic_refine(env, int(idx[np.argmax(env[idx])])) / fs - maxlag
        else:
            idx = np.flatnonzero((lags >= -t2 + dap) & (lags <= -t1 + dap))
            t_neg = _parabolic_refine(env, int(idx[np.argmax(env[idx])])) / fs - maxlag
            t_est = 2.0 * dap - t_neg

        c_ext = _extract_interp(y, -maxlag, fs, t_est + ext_t)
        a_ext = _extract_interp(y, -maxlag, fs, (2.0 * dap - t_est) - ext_t)

        n_scores = 4 * n_half + 1
        scores = np.empty(n_scores, dtype=np.float64)
        l_grid = np.empty(n_scores, dtype=np.float64)
        i0 = n_shift
        s_idx = 0
        for m in range(-n_half, n_half + 1):
            for extra in (0, 1):
                if m == n_half and extra == 1:
                    continue
                cw = c_ext[i0 + m + extra : i0 + m + extra + n_win]
                aw = a_ext[i0 - m : i0 - m + n_win]
                denom = np.sqrt(np.dot(cw, cw) * np.dot(aw, aw)) + 1e-30
                scores[s_idx] = float(np.dot(cw, aw) / denom)
                l_grid[s_idx] = (2 * m + extra) * dt_fine
                s_idx += 1
        scores = scores[:s_idx]
        l_grid = l_grid[:s_idx]
        k_best = int(np.argmax(scores))
        if 0 < k_best < len(scores) - 1:
            l_best = float(l_grid[0] + _parabolic_refine(scores, k_best) * dt_fine)
        else:
            l_best = float(l_grid[k_best])
        d[q] = 2.0 * dap + l_best
        cc_sym[q] = float(scores[k_best])
        ok[q] = True

    n_elig = int(elig.sum())
    pass_share = float(ok.sum() / n_elig) if n_elig > 0 else 0.0
    return {"d": d, "ok": ok, "cc_sym": cc_sym, "pass_share": pass_share, "n_elig": n_elig}


def measure_rcf_shifts(ccf_win_filt, rcf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range):
    """Measure window lag shift relative to the full-stack RCF (Hable et al. 2018, Sec. 3.3)."""
    npair, nlag = ccf_win_filt.shape
    lags = np.linspace(-maxlag, maxlag, nlag)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    tc = 1.0 / (0.5 * (f_lo + f_hi))
    max_shift_s = min(0.25 * maxlag, max(5.0, 2.0 / f_lo))
    max_samp = max(1, int(round(max_shift_s * fs)))

    d = np.full(npair, np.nan, dtype=np.float64)
    cc_max = np.zeros(npair, dtype=np.float64)
    ok = np.zeros(npair, dtype=bool)

    for q in range(npair):
        r = dist_km[q]
        t1 = r / v_fast
        t2 = max(r / v_slow, t1 + tc)
        if t2 >= maxlag - 0.5 * tc:
            continue
        y = ccf_win_filt[q]
        ref = rcf_filt[q]
        sig = ((lags >= t1 - max_shift_s) & (lags <= t2 + max_shift_s)) | (
            (lags >= -t2 - max_shift_s) & (lags <= -t1 + max_shift_s)
        )
        n_start = min(t2 + 2.0 / f_lo, 0.85 * maxlag)
        np_m = (lags > n_start) & (lags < 0.95 * maxlag)
        nn_m = (lags < -n_start) & (lags > -0.95 * maxlag)
        if np_m.sum() < 10 or nn_m.sum() < 10 or sig.sum() < 5:
            continue
        sp = float(np.max(np.abs(y[(lags >= t1) & (lags <= t2)])) / (np.sqrt(np.mean(y[np_m] ** 2)) + 1e-30))
        sn = float(np.max(np.abs(y[(lags >= -t2) & (lags <= -t1)])) / (np.sqrt(np.mean(y[nn_m] ** 2)) + 1e-30))
        if max(sp, sn) < SNR_RCF:
            continue

        yw = np.where(sig, y, 0.0)
        rw = np.where(sig, ref, 0.0)
        norm = np.sqrt(np.dot(yw, yw) * np.dot(rw, rw)) + 1e-30
        if norm < 1e-25:
            continue
        scores = np.empty(2 * max_samp + 1, dtype=np.float64)
        for idx, s in enumerate(range(-max_samp, max_samp + 1)):
            if s == 0:
                val = np.dot(yw, rw)
            elif s > 0:
                val = np.dot(yw[s:], rw[:-s])
            else:
                val = np.dot(yw[:s], rw[-s:])
            scores[idx] = val / norm
        k_best = int(np.argmax(scores))
        if scores[k_best] <= 0.0:
            continue
        d[q] = (_parabolic_refine(scores, k_best) - max_samp) / fs
        cc_max[q] = float(scores[k_best])
        ok[q] = True

    return {"d": d, "cc": cc_max, "ok": ok}


def _active_stations(i_idx, j_idx, n_sta, min_pairs=2):
    """Stations in the largest connected component with at least min_pairs valid measurements."""
    keep = np.ones(len(i_idx), dtype=bool)
    while True:
        if not keep.any():
            return np.array([], dtype=int), np.zeros(len(i_idx), dtype=bool)
        deg = np.bincount(i_idx[keep], minlength=n_sta) + np.bincount(j_idx[keep], minlength=n_sta)
        bad = deg < min_pairs
        new_keep = keep & (~bad[i_idx]) & (~bad[j_idx])
        if np.array_equal(new_keep, keep):
            break
        keep = new_keep
    ii, jj = i_idx[keep], j_idx[keep]
    adj = csr_matrix((np.ones(2 * len(ii)), (np.r_[ii, jj], np.r_[jj, ii])), shape=(n_sta, n_sta))
    n_comp, labels = connected_components(adj, directed=False)
    deg = np.bincount(ii, minlength=n_sta) + np.bincount(jj, minlength=n_sta)
    best = int(np.argmax([int(np.sum((labels == c) & (deg > 0))) for c in range(n_comp)]))
    active = np.flatnonzero((labels == best) & (deg > 0))
    return active, np.isin(i_idx, active) & np.isin(j_idx, active) & keep


def invert_network(i_idx, j_idx, d, weights, n_sta, factor=2.0, min_pairs=2):
    """Weighted least-squares inversion via direct SVD (Weemstra et al. 2021, eqs. 12-13, 16-17)."""
    valid = np.isfinite(d) & np.isfinite(weights) & (weights > 0)
    iv, jv, dv, wv = i_idx[valid], j_idx[valid], d[valid], weights[valid]
    active, in_comp = _active_stations(iv, jv, n_sta, min_pairs=min_pairs)
    tau = np.full(n_sta, np.nan, dtype=np.float64)
    sigma = np.full(n_sta, np.nan, dtype=np.float64)
    n_used = np.zeros(n_sta, dtype=int)
    if len(active) < 2 or in_comp.sum() < 2:
        return {"tau": tau, "sigma": sigma, "n_used": n_used, "n_obs": int(in_comp.sum()), "rms_res": np.nan}

    iv, jv, dv, wv = iv[in_comp], jv[in_comp], dv[in_comp], wv[in_comp]
    loc_i = np.searchsorted(active, iv)
    loc_j = np.searchsorted(active, jv)
    m_obs, n_act = len(dv), len(active)
    A = np.zeros((m_obs, n_act), dtype=np.float64)
    rows = np.arange(m_obs)
    A[rows, loc_i] = factor
    A[rows, loc_j] = -factor

    w = wv / np.max(wv)
    Aw = A * w[:, None]
    dw = dv * w
    U, s_vals, Vt = np.linalg.svd(Aw, full_matrices=False)
    tol = 1e-10 * s_vals[0] if s_vals.size and s_vals[0] > 0.0 else 0.0
    keep = s_vals > tol
    rank = int(keep.sum())
    x = Vt[keep].T @ ((U[:, keep].T @ dw) / s_vals[keep])
    res_w = dw - Aw @ x
    dof = max(1, m_obs - rank)
    sigma2 = float(np.dot(res_w, res_w) / dof)
    cov_diag = sigma2 * np.sum((Vt[keep].T / s_vals[keep]) ** 2, axis=1)

    tau[active] = x - float(np.median(x))
    sigma[active] = np.sqrt(np.maximum(0.0, cov_diag))
    n_used[active] = np.bincount(loc_i, minlength=n_act) + np.bincount(loc_j, minlength=n_act)
    rms_res = float(np.sqrt(np.mean((dv - A @ x) ** 2)))
    return {"tau": tau, "sigma": sigma, "n_used": n_used, "n_obs": int(m_obs), "rms_res": rms_res}


def iterative_symmetry(ccf_raw, i_idx, j_idx, dist_km, n_sta, fs, maxlag, bands, vel_range):
    """Run 2 iterations per band from coarse to fine, carrying a priori estimates forward."""
    tau_ap = np.zeros(n_sta, dtype=np.float64)
    last_m = None
    last_inv = None
    for b_idx, (f_lo, f_hi) in enumerate(bands):
        filt = bandpass_ccf(ccf_raw, fs, f_lo, f_hi)
        up = UPSAMPLE_COARSE if b_idx < len(bands) - 1 else UPSAMPLE_FINE
        for _ in range(2):
            ap_pair = tau_ap[i_idx] - tau_ap[j_idx]
            last_m = measure_symmetry(filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=ap_pair, upsample=up)
            last_inv = invert_network(i_idx, j_idx, last_m["d"], dist_km, n_sta, factor=2.0)
            tau_ap = np.where(np.isfinite(last_inv["tau"]), last_inv["tau"], 0.0)
    return last_m, last_inv


def _judge_stations(mean_tau, offset, error, var_s, var_err, quarter_period_s):
    """Return per-station check flag, max |offset|, drift range, and window indices of min/max."""
    n_win, n_sta = offset.shape
    check = np.full(n_sta, "", dtype="U24")
    max_abs = np.full(n_sta, np.nan)
    drift = np.full(n_sta, np.nan)
    idx_min = np.zeros(n_sta, dtype=int)
    idx_max = np.zeros(n_sta, dtype=int)
    for s in range(n_sta):
        if not np.isfinite(mean_tau[s]):
            check[s] = "too few pairs"
            continue
        ok = np.isfinite(offset[:, s]) & np.isfinite(error[:, s])
        if ok.any():
            max_abs[s] = float(np.max(np.abs(offset[ok, s])))
            has_off = bool(
                np.any(
                    (np.abs(offset[ok, s]) > SIGMA_MULT * error[ok, s]) & (np.abs(offset[ok, s]) >= quarter_period_s)
                )
            )
        else:
            has_off = False
        has_drift = False
        if n_win >= 2:
            vok = np.isfinite(var_s[:, s]) & np.isfinite(var_err[:, s])
            if vok.sum() >= 2:
                vi = np.flatnonzero(vok)
                i_lo = int(vi[np.argmin(var_s[vi, s])])
                i_hi = int(vi[np.argmax(var_s[vi, s])])
                idx_min[s], idx_max[s] = i_lo, i_hi
                drift[s] = float(var_s[i_hi, s] - var_s[i_lo, s])
                d_err = float(np.hypot(var_err[i_lo, s], var_err[i_hi, s]))
                has_drift = (drift[s] >= quarter_period_s) and (drift[s] > SIGMA_MULT * d_err)
        if has_drift:
            check[s] = "drift/jump"
        elif has_off:
            check[s] = "offset"
    return check, max_abs, drift, idx_min, idx_max


def run(cfg):
    need(cfg, STEPS["cc"].folder)
    cc_data = data_dir(cfg, STEPS["cc"].folder)
    stack_path = os.path.join(cc_data, "stack.h5")
    with h5py.File(stack_path, "r") as h:
        if bool(h.attrs.get("one_sided", False)):
            raise C.ConfigError("swant clock requires two-sided correlations (positive and negative lags)")
        sta1 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta1"][:]])
        sta2 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta2"][:]])
        lon1, lat1 = h["lon1"][:].astype(np.float64), h["lat1"][:].astype(np.float64)
        lon2, lat2 = h["lon2"][:].astype(np.float64), h["lat2"][:].astype(np.float64)
        dist_km = h["dist_km"][:].astype(np.float64)
        fs = float(h.attrs["fs"])
        maxlag = float(h.attrs["maxlag"])
        fmin = float(h.attrs["fmin"])
        fmax = float(h.attrs["fmax"])
        stack_ccf = h["ccf"][:].astype(np.float64)
        day_names = [s.decode() if isinstance(s, bytes) else s for s in h["days"][:]] if "days" in h else []

    days_dir = os.path.join(cc_data, "days")
    day_files = [os.path.join(days_dir, name) for name in day_names if os.path.exists(os.path.join(days_dir, name))]
    stations = np.array(sorted(set(sta1) | set(sta2)))
    sta_to_idx = {s: k for k, s in enumerate(stations)}
    n_sta = len(stations)
    i_idx = np.array([sta_to_idx[s] for s in sta1], dtype=int)
    j_idx = np.array([sta_to_idx[s] for s in sta2], dtype=int)
    lon = np.zeros(n_sta, dtype=np.float64)
    lat = np.zeros(n_sta, dtype=np.float64)
    for q in range(len(i_idx)):
        lon[i_idx[q]], lat[i_idx[q]] = lon1[q], lat1[q]
        lon[j_idx[q]], lat[j_idx[q]] = lon2[q], lat2[q]

    vel_range = (float(cfg["data"]["velocity_range_kms"][0]), float(cfg["data"]["velocity_range_kms"][1]))
    npair, nlag = stack_ccf.shape
    f_hi_data = min(fmax, 0.4 * fs)
    quarter_period_s = 1.0 / (4.0 * f_hi_data)

    with Step(cfg, FOLDER, ["data", "cc", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        resources.limit_threads(n_cores)
        step.say("cores: %d (%s)" % (n_cores, how))

        bands = choose_bands(stack_ccf, dist_km, fs, maxlag, fmin, fmax, vel_range)
        fine_band = bands[-1]
        step.derive("bands_hz", [[float("%.3g" % a), float("%.3g" % b)] for a, b in bands], "two-sided SNR")
        step.derive("quarter_period_s", round(quarter_period_s, 4), "1 / (4 * fmax)")

        if len(day_files) >= 2:
            win_days = choose_window_days(day_files, dist_km, fs, maxlag, npair, nlag, fine_band, vel_range)
            edges = partition_days(len(day_files), win_days)
        else:
            win_days = max(1, len(day_files))
            edges = [(0, max(1, len(day_files)))]
        n_win = len(edges)
        step.derive("window_days", int(win_days), "smallest window with >= 50 % two-sided SNR pass rate")

        if n_win >= 2:
            step.say("measuring %d time windows (%d days each) relative to the full stack" % (n_win, win_days))
            win_stacks = []
            rcf = np.zeros((npair, nlag), dtype=np.float64)
            rcf_w = np.zeros(npair, dtype=np.float64)
            for d0, d1 in edges:
                cw, ws = _make_window_stack(day_files, d0, d1, npair, nlag)
                win_stacks.append(cw)
                rcf += cw * ws[:, None]
                rcf_w += ws
            nz = rcf_w > 0
            rcf[nz] /= rcf_w[nz, None]

            rcf_filt = bandpass_ccf(rcf, fs, fine_band[0], fine_band[1])
            m2_raw = [
                measure_rcf_shifts(
                    bandpass_ccf(cw, fs, fine_band[0], fine_band[1]),
                    rcf_filt,
                    dist_km,
                    fs,
                    maxlag,
                    *fine_band,
                    vel_range,
                )
                for cw in win_stacks
            ]
            cc_mat = np.array([m["cc"] for m in m2_raw])
            with np.errstate(invalid="ignore"):
                cc_av = np.nanmean(np.where(cc_mat > 0, cc_mat, np.nan), axis=0)
            var_s = np.full((n_win, n_sta), np.nan, dtype=np.float64)
            var_err = np.full((n_win, n_sta), np.nan, dtype=np.float64)
            for k, mr in enumerate(m2_raw):
                keep = mr["ok"] & np.isfinite(cc_av) & (mr["cc"] >= RCF_CC_RATIO * cc_av)
                inv = invert_network(
                    i_idx,
                    j_idx,
                    np.where(keep, mr["d"], np.nan),
                    np.where(keep, mr["cc"] ** 2, np.nan),
                    n_sta,
                    factor=1.0,
                )
                var_s[k] = inv["tau"]
                var_err[k] = inv["sigma"]

            aligned = np.zeros((npair, nlag), dtype=np.float64)
            for k, cw in enumerate(win_stacks):
                dt_k = np.nan_to_num(var_s[k])
                aligned += shift_ccf(cw, fs, -(dt_k[i_idx] - dt_k[j_idx]))
            aligned /= n_win
            sym_m, sym_inv = iterative_symmetry(aligned, i_idx, j_idx, dist_km, n_sta, fs, maxlag, bands, vel_range)
            mean_tau = sym_inv["tau"]
            mean_err = sym_inv["sigma"]
            with np.errstate(invalid="ignore"):
                var_centered = var_s - np.nanmean(var_s, axis=0, keepdims=True)
            offset = mean_tau[None, :] + var_centered
            error = np.hypot(mean_err[None, :], var_err)
            win_labels = [
                (
                    os.path.splitext(os.path.basename(day_files[d0]))[0],
                    os.path.splitext(os.path.basename(day_files[d1 - 1]))[0],
                    0.5 * (d0 + d1 - 1) + 1.0,
                )
                for d0, d1 in edges
            ]
        else:
            step.say("no daily correlation files for multiple windows: checking the static stack offset only")
            sym_m, sym_inv = iterative_symmetry(stack_ccf, i_idx, j_idx, dist_km, n_sta, fs, maxlag, bands, vel_range)
            mean_tau = sym_inv["tau"]
            mean_err = sym_inv["sigma"]
            var_s = np.zeros((1, n_sta), dtype=np.float64)
            var_err = np.zeros((1, n_sta), dtype=np.float64)
            offset = mean_tau[None, :]
            error = mean_err[None, :]
            win_labels = [("all", "all", 1.0)]

        check, max_abs, drift, idx_min, idx_max = _judge_stations(
            mean_tau, offset, error, var_s, var_err, quarter_period_s
        )
        pass_share = float(sym_m["pass_share"])
        rms_res = float(sym_inv["rms_res"])

        with open(step.path("clocks.csv"), "w") as fh:
            fh.write("station,window,start_day,end_day,mid_day,offset_s,error_s,var_s,var_error_s,n_pairs\n")
            for k, (sd, ed, md) in enumerate(win_labels):
                for s in range(n_sta):
                    fh.write(
                        "%s,%d,%s,%s,%.2f,%.4f,%.4f,%.4f,%.4f,%d\n"
                        % (
                            stations[s],
                            k + 1,
                            sd,
                            ed,
                            md,
                            offset[k, s],
                            error[k, s],
                            var_s[k, s],
                            var_err[k, s],
                            int(sym_inv["n_used"][s]),
                        )
                    )

        with open(step.path("stations.csv"), "w") as fh:
            fh.write(
                "station,lon,lat,mean_offset_s,mean_error_s,max_abs_offset_s,drift_range_s,"
                "drift_start_day,drift_end_day,n_pairs,check\n"
            )
            for s in range(n_sta):
                d_sd = win_labels[idx_min[s]][0] if np.isfinite(drift[s]) else ""
                d_ed = win_labels[idx_max[s]][1] if np.isfinite(drift[s]) else ""
                fh.write(
                    "%s,%.6f,%.6f,%.4f,%.4f,%.4f,%.4f,%s,%s,%d,%s\n"
                    % (
                        stations[s],
                        lon[s],
                        lat[s],
                        mean_tau[s],
                        mean_err[s],
                        max_abs[s],
                        drift[s],
                        d_sd,
                        d_ed,
                        int(sym_inv["n_used"][s]),
                        check[s],
                    )
                )

        with open(step.path("bands.csv"), "w") as fh:
            fh.write("fmin_hz,fmax_hz,window_days,n_windows,pass_share,rms_res_s,quarter_period_s\n")
            for a, b in bands:
                fh.write(
                    "%.4g,%.4g,%d,%d,%.4f,%.4f,%.4f\n" % (a, b, win_days, n_win, pass_share, rms_res, quarter_period_s)
                )

        step.say(
            "a shift of all stations together cannot be seen here; symmetry pass share %.0f %%, "
            "residual rms %.3f s, quarter period %.3f s" % (100.0 * pass_share, rms_res, quarter_period_s)
        )
        if pass_share < MIN_PASS_SHARE:
            step.say(
                "WARNING: fewer than %.0f %% of eligible pairs pass two-sided SNR >= %.0f (noise may be strongly "
                "one-sided): static clock offsets can be biased by noise directionality; trust temporal drift/jump "
                "estimates over static offsets" % (100.0 * MIN_PASS_SHARE, SNR_SYM)
            )
        for what in np.unique(check[check != ""]):
            items = []
            for s in np.flatnonzero(check == what):
                if what == "drift/jump":
                    items.append(
                        "%s (range %.2f s, %s to %s)"
                        % (stations[s], drift[s], win_labels[idx_min[s]][0], win_labels[idx_max[s]][1])
                    )
                elif what == "offset":
                    items.append("%s (%+.2f s)" % (stations[s], mean_tau[s]))
                else:
                    items.append(stations[s])
            step.say("WARNING: %s: %s" % (what, ", ".join(items)))

        step.number("stations", n_sta)
        step.number("windows", n_win)
        step.number("stations that need a look", int((check != "").sum()))
        step.draw()
