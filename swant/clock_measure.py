"""Signal-processing measurements for swant clock: filtering, shifting, SNR, envelope & waveform symmetry, and RCF lag."""

from concurrent.futures import ThreadPoolExecutor

import h5py
import numpy as np
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.signal import butter, hilbert, sosfiltfilt

DIST_WL = 1.5  # minimum separation in wavelengths (Weemstra et al. 2021, Sec. 5 & 8)
SNR_SYM = 5.0  # minimum causal and acausal SNR for symmetry (Weemstra et al. 2021, Sec. 8-9)
SNR_RCF = 1.0  # minimum branch SNR for window-to-RCF cross-correlation (Hable et al. 2018, Sec. 3.2, p. 2018)
RCF_CC_RATIO = 0.85  # keep windows with CC >= 0.85 * pair mean CC (Hable et al. 2018, Sec. 3.3)
UPSAMPLE_COARSE = 4
UPSAMPLE_FINE = 10
MAX_BAND_SAMPLE = 400  # pairs inspected when selecting the frequency band
WINDOW_CANDIDATES = (1, 3, 5, 10, 15, 30)  # days, smallest giving median eligible two-sided SNR >= SNR_SYM
MAXLAG_FRAC = 0.85  # fraction of maxlag reserved for signal window + clock shift
COARSE_PERIODS = 3.0  # largest clock error looked for, in periods of the coarsest band; twice as far is searched, so
# that a larger one is found out there and refused, not taken for the best fit within the bound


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


def _noise_rms_outside(y, lags, t1, t2, dap, f_lo, maxlag):
    """Estimate causal and acausal background noise RMS outside the shifted signal windows."""
    pad = 2.0 / f_lo
    np_m = (lags > t2 + dap + pad) & (lags < 0.95 * maxlag)
    nn_m = (lags < -t2 + dap - pad) & (lags > -0.95 * maxlag)
    sig_m = ((lags >= t1 + dap - pad) & (lags <= t2 + dap + pad)) | (
        (lags >= -t2 + dap - pad) & (lags <= -t1 + dap + pad)
    )
    outer_m = (~sig_m) & (np.abs(lags) < 0.95 * maxlag)
    fallback = float(1.4826 * np.median(np.abs(y[outer_m]))) if outer_m.sum() >= 10 else 0.0
    if fallback <= 0.0 and outer_m.sum() >= 10:
        fallback = float(np.sqrt(np.mean(y[outer_m] ** 2)))
    rp = float(np.sqrt(np.mean(y[np_m] ** 2))) if np_m.sum() >= 10 else fallback
    rn = float(np.sqrt(np.mean(y[nn_m] ** 2))) if nn_m.sum() >= 10 else fallback
    if rp <= 0.0:
        rp = fallback
    if rn <= 0.0:
        rn = fallback
    return rp, rn


def branch_snrs(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=None):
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
        if t2 + abs(dap) >= MAXLAG_FRAC * maxlag:
            elig[q] = False
            continue
        y = ccf_filt[q]
        pos_m = (lags >= t1 + dap) & (lags <= t2 + dap)
        neg_m = (lags >= -t2 + dap) & (lags <= -t1 + dap)
        if pos_m.sum() < 3 or neg_m.sum() < 3:
            elig[q] = False
            continue
        rp, rn = _noise_rms_outside(y, lags, t1, t2, dap, f_lo, maxlag)
        if rp <= 0.0 or rn <= 0.0:
            elig[q] = False
            continue
        snr_pos[q] = float(np.max(np.abs(y[pos_m])) / (rp + 1e-30))
        snr_neg[q] = float(np.max(np.abs(y[neg_m])) / (rn + 1e-30))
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
        sp, sn, elig = branch_snrs(filt, sub_d, fs, maxlag, f_lo, f_hi, vel_range)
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


def window_count_sum(day_files, d0, d1):
    """Total segment count across day files [d0, d1), reading only the count dataset."""
    total = 0.0
    for path in day_files[d0:d1]:
        with h5py.File(path, "r") as h:
            total += float(np.sum(h["count"][:]))
    return total


def make_window_stack(day_files, d0, d1, npair, nlag):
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
    """Smallest candidate window length where the median eligible pair has two-sided SNR >= SNR_SYM."""
    n_days = len(day_files)
    if n_days < 2:
        return n_days
    f_lo, f_hi = fine_band
    cands = [w for w in WINDOW_CANDIDATES if w <= max(1, n_days // 2)]
    if not cands:
        return 1
    for w in cands:
        starts = [0] if w >= n_days else sorted({0, (n_days - w) // 2, n_days - w})
        meds = []
        for d0 in starts:
            cw, _ = make_window_stack(day_files, d0, d0 + w, npair, nlag)
            filt = bandpass_ccf(cw, fs, f_lo, f_hi)
            sp, sn, elig = branch_snrs(filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range)
            if elig.any():
                meds.append(float(np.median(np.minimum(sp[elig], sn[elig]))))
        if meds and float(np.median(meds)) >= SNR_SYM:
            return w
    return cands[-1]


def max_measurable_offset(dist_km, maxlag, f_lo, f_hi, vel_range):
    """Median measurable single-station clock offset bound min(0.85 * maxlag - t2, 3 * T_coarse)."""
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    v_ref = 0.5 * (v_slow + v_fast)
    fc = 0.5 * (f_lo + f_hi)
    tc = 1.0 / fc
    elig = dist_km >= DIST_WL * (v_ref / fc)
    if not elig.any():
        return 0.0
    t1 = dist_km[elig] / v_fast
    t2 = np.maximum(dist_km[elig] / v_slow, t1 + tc)
    dmax = np.minimum(MAXLAG_FRAC * maxlag - t2, COARSE_PERIODS * tc)
    pos = dmax[dmax > 0]
    return float(np.median(pos)) if pos.size else 0.0


def _parallel_map(fn, items, n_cores):
    if n_cores <= 1 or len(items) < 8:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(max_workers=n_cores) as pool:
        return list(pool.map(fn, items))


def measure_coarse_symmetry(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, n_cores=1):
    """Coarse full-range clock-shift measurement using coherence-weighted waveform symmetry.

    Runs on the coarsest band, scanning integer lags Delta within min(0.85 * maxlag - t2, 2 * 3 * T_coarse).
    Maximizes cc = sum(y_+ * y_-) / (||y_+|| ||y_-||) times the share of the energy of the correlation in the two
    windows, over shifts where both shifted windows have peak/noise_rms >= SNR_SYM and cc > 0.2. Returns d = 2 * Delta.
    """
    npair, nlag = ccf_filt.shape
    center = (nlag - 1) // 2
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    v_ref = 0.5 * (v_slow + v_fast)
    fc = 0.5 * (f_lo + f_hi)
    tc = 1.0 / fc
    cap_s = 2 * COARSE_PERIODS * tc
    elig = dist_km >= DIST_WL * (v_ref / fc)

    d = np.full(npair, np.nan, dtype=np.float64)
    ok = np.zeros(npair, dtype=bool)
    dmax_list = []

    pairs = np.flatnonzero(elig)

    def _one(q):
        r = dist_km[q]
        t1 = r / v_fast
        t2 = max(r / v_slow, t1 + tc)
        dmax_q = min(MAXLAG_FRAC * maxlag - t2, cap_s)
        if dmax_q <= 0.0:
            return q, np.nan, False, np.nan
        y = ccf_filt[q]
        total = float(np.sum(y**2))
        noise_rms = float(1.4826 * np.median(np.abs(y)))
        if noise_rms <= 1e-30:
            noise_rms = float(np.sqrt(np.mean(y**2)))
        if noise_rms <= 1e-30:
            return q, np.nan, False, dmax_q

        n1 = int(np.ceil(t1 * fs))
        n2 = int(np.floor(t2 * fs))
        if n2 <= n1 + 1:
            return q, np.nan, False, dmax_q
        half_span = int(np.floor(dmax_q * fs))
        if half_span < 1:
            return q, np.nan, False, dmax_q

        m_min = max(-half_span, n2 - center)
        m_max = min(half_span, (nlag - 1 - center) - n2)
        if m_max <= m_min:
            return q, np.nan, False, dmax_q

        ms = np.arange(m_min, m_max + 1, dtype=int)
        ks = np.arange(n1, n2 + 1, dtype=int)
        best_sc = 0.0
        best_m = 0
        for c0 in range(0, len(ms), 256):
            mc = ms[c0 : c0 + 256]
            yp = y[(center + mc[:, None]) + ks[None, :]]
            yn = y[(center + mc[:, None]) - ks[None, :]]
            sp = np.max(np.abs(yp), axis=1) / noise_rms
            sn = np.max(np.abs(yn), axis=1) / noise_rms
            ok_m = (sp >= SNR_SYM) & (sn >= SNR_SYM)
            if not ok_m.any():
                continue
            ep, en = np.sum(yp * yp, axis=1), np.sum(yn * yn, axis=1)
            cc = np.sum(yp * yn, axis=1) / (np.sqrt(ep * en) + 1e-30)
            # the share of the energy in the two windows: about the peak of the stronger side the correlation is
            # symmetric too, but that peak is then in neither window
            val = np.where(ok_m & (cc > 0.2), cc * (ep + en) / total, -1.0)
            k = int(np.argmax(val))
            if val[k] > best_sc:
                best_sc = float(val[k])
                best_m = int(mc[k])
        if best_sc <= 0.0:
            return q, np.nan, False, dmax_q
        return q, 2.0 * best_m / fs, True, dmax_q

    for q, dq, okq, dmax_q in _parallel_map(_one, pairs, n_cores):
        if np.isfinite(dmax_q):
            dmax_list.append(dmax_q)
        if okq:
            d[q] = dq
            ok[q] = True

    n_elig = len(dmax_list)
    pass_share = float(ok.sum() / n_elig) if n_elig > 0 else 0.0
    return {"d": d, "ok": ok, "pass_share": pass_share, "n_elig": n_elig}


def measure_symmetry(
    ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=None, upsample=UPSAMPLE_FINE, n_cores=1
):
    """Measure t_app^+ + t_app^- = 2 * (dt_i - dt_j) via causal-acausal time symmetry.

    Follows Weemstra et al. (2021, Sec. 5, Fig. 5) and Naranjo et al. (2024, OCloC TIMING_ERR_INV.F90).
    """
    npair, nlag = ccf_filt.shape
    lags = np.linspace(-maxlag, maxlag, nlag)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    fc = 0.5 * (f_lo + f_hi)
    tc = 1.0 / fc
    ap = np.zeros(npair, dtype=np.float64) if apriori is None else np.asarray(apriori, dtype=np.float64)

    sp, sn, elig = branch_snrs(ccf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=ap)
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
    i0 = n_shift

    good_snr = np.flatnonzero(elig & (sp >= SNR_SYM) & (sn >= SNR_SYM))

    def _one(q):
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
        return q, 2.0 * dap + l_best, float(scores[k_best])

    for q, dq, ccq in _parallel_map(_one, good_snr, n_cores):
        d[q] = dq
        cc_sym[q] = ccq
        ok[q] = True

    n_elig = int(elig.sum())
    pass_share = float(ok.sum() / n_elig) if n_elig > 0 else 0.0
    return {"d": d, "ok": ok, "cc_sym": cc_sym, "pass_share": pass_share, "n_elig": n_elig}


def measure_rcf_shifts(ccf_win_filt, rcf_filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, n_cores=1):
    """Measure window lag shift relative to the RCF (Hable et al. 2018, Sec. 3.2-3.3).

    Vectorized chunked FFT waveform cross-correlation (512 pairs per chunk) over [-max_shift_s, +max_shift_s]
    with parabolic sub-sample refinement.
    """
    npair, nlag = ccf_win_filt.shape
    lags = np.linspace(-maxlag, maxlag, nlag)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    tc = 1.0 / (0.5 * (f_lo + f_hi))
    max_shift_s = min(0.25 * maxlag, max(5.0, 2.0 / f_lo))
    max_samp = max(1, int(round(max_shift_s * fs)))
    nfft = next_fast_len(2 * nlag)
    s_grid = np.arange(-max_samp, max_samp + 1, dtype=int)
    s_idx = s_grid % nfft

    t1 = dist_km / v_fast
    t2 = np.maximum(dist_km / v_slow, t1 + tc)
    valid_r = t2 < MAXLAG_FRAC * maxlag

    d = np.full(npair, np.nan, dtype=np.float64)
    cc_max = np.zeros(npair, dtype=np.float64)
    ok = np.zeros(npair, dtype=bool)

    chunks = [(c0, min(npair, c0 + 512)) for c0 in range(0, npair, 512)]

    def _one_chunk(bounds):
        c0, c1 = bounds
        idx = np.arange(c0, c1)
        idx = idx[valid_r[idx]]
        if not len(idx):
            return []
        y = ccf_win_filt[idx]
        ref = rcf_filt[idx]
        t1c = t1[idx][:, None]
        t2c = t2[idx][:, None]
        sig = ((lags[None, :] >= t1c - max_shift_s) & (lags[None, :] <= t2c + max_shift_s)) | (
            (lags[None, :] >= -t2c - max_shift_s) & (lags[None, :] <= -t1c + max_shift_s)
        )
        outer = (~sig) & (np.abs(lags[None, :]) < 0.95 * maxlag)
        noise = np.sqrt(np.sum(np.where(outer, y * y, 0.0), axis=1) / np.maximum(outer.sum(axis=1), 1)) + 1e-30
        sig_pk = np.max(np.abs(np.where(sig, y, 0.0)), axis=1)
        good = (sig_pk / noise) >= SNR_RCF
        if not good.any():
            return []
        idx = idx[good]
        yw = np.where(sig[good], y[good], 0.0)
        rw = np.where(sig[good], ref[good], 0.0)
        norm = np.sqrt(np.sum(yw * yw, axis=1) * np.sum(rw * rw, axis=1)) + 1e-30
        cc = irfft(rfft(yw, n=nfft, axis=1) * np.conj(rfft(rw, n=nfft, axis=1)), n=nfft, axis=1) / norm[:, None]
        sc = cc[:, s_idx]
        kb = np.argmax(sc, axis=1)
        out = []
        for m_i, q in enumerate(idx):
            k = int(kb[m_i])
            if sc[m_i, k] <= 0.0:
                continue
            s_ref = _parabolic_refine(sc[m_i], k) - max_samp
            out.append((int(q), s_ref / fs, float(sc[m_i, k])))
        return out

    for chunk_out in _parallel_map(_one_chunk, chunks, n_cores):
        for q, dq, ccq in chunk_out:
            d[q] = dq
            cc_max[q] = ccq
            ok[q] = True

    return {"d": d, "cc": cc_max, "ok": ok}
