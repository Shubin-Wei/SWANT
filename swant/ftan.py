"""Frequency-time analysis of one-sided signals (FTAN): Gaussian filter widths, group arrivals, phases and the cycle
count along frequency; steps 2-5 of swant.dispersion, which holds the references and the quality control."""

import numpy as np
from scipy.signal import find_peaks
from scipy.special import h2vp, hankel2

from .signal import analytic_bank, analytic_filters, runs_of, taper_end, taper_samples

# Width of the Gaussian filters against pair distance, EGFAnalysisTimeFreq.m line 1090 (Yao et al. 2006): distance
# (km) and alpha, linear in between; 5 for the paths of a dense array, narrower filters on longer paths, where the
# dispersed wave train is longer
ALPHA_TABLE = (
    (0.0, 100.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 20000.0),
    (5.0, 8.0, 12.0, 20.0, 25.0, 35.0, 50.0, 75.0),
)


def alpha_of(dist):
    """alpha of the Gaussian filters of a pair dist km apart (ALPHA_TABLE)."""
    return np.interp(dist, *ALPHA_TABLE)


def alpha_for_freqs(dist, freqs, c_ref, mode="wavelength", *, isolated=False):
    """Filter width alpha at each frequency.

    Distance mode uses the EGFAnalysisTimeFreq table in both passes. In wavelength mode,
    s = max(1, N_lambda / 3) controls alpha: the filtered packet is shortest for alpha = pi N_lambda (c / U)
    |d ln U / d ln f| (Inston et al. 1971; Cara 1973), proportional to N_lambda.  The first bank uses 5 sqrt(s) to
    locate the arrival, the second, on the isolated signal, 5 s.
    Both banks respect the distance floor and a maximum alpha of 50.
    """
    freqs = np.asarray(freqs, float)
    base = float(alpha_of(dist))
    if mode == "distance":
        return np.full(freqs.shape, base, dtype=float)
    if mode != "wavelength":
        raise ValueError(f"unknown alpha_mode {mode!r}; expected 'wavelength' or 'distance'")
    c_arr = np.asarray(c_ref, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        n_wl = np.where(np.isfinite(c_arr) & (c_arr > 0), dist * freqs / c_arr, 3.0)
    scale = np.maximum(n_wl, 3.0) / 3.0
    scaled = 5.0 * (scale if isolated else np.sqrt(scale))
    return np.clip(np.maximum(base, scaled), 5.0, 50.0)


def hankel_correct(c, freqs, dist, n_iter=4, love=False):
    """Exact finite-distance Hankel phase correction for the far-field pi/4 approximation.

    Solves kr = kr_est + arg(H0^(2)(kr) * conj(sqrt(2/(pi kr)) exp(-i (kr - pi/4)))) by fixed-point iteration
    (cf. Bensen et al. 2007; cwt_picking).  Lowers c by ~0.08% at 2 wavelengths and vanishes as (kr)^(-2).
    love: transverse correlations, J0 - J2 instead of J0 (Aki 1957; Haney et al. 2012): (H0^(2) - H2^(2)) / 2, the
    derivative of H1^(2), of the same far field, whose phase runs ahead by 7 / (8 kr) instead of behind by 1 / (8 kr).
    Raises c by 0.56 % at 2 wavelengths and 0.25 % at 3.
    """
    c_arr = np.asarray(c, float)
    f_arr = np.asarray(freqs, float)
    out = c_arr.copy()
    ok = np.isfinite(c_arr) & (c_arr > 0) & np.isfinite(f_arr) & (f_arr > 0)
    if not np.any(ok):
        return out
    kr_est = 2.0 * np.pi * np.broadcast_to(f_arr, c_arr.shape)[ok] * dist / c_arr[ok]
    kr = kr_est.copy()
    for _ in range(n_iter):
        exact = h2vp(1, kr) if love else hankel2(0, kr)
        far = np.sqrt(2.0 / (np.pi * kr)) * np.exp(-1j * (kr - np.pi / 4.0))
        kr = kr_est + np.angle(exact * np.conj(far))
    out[ok] = 2.0 * np.pi * np.broadcast_to(f_arr, c_arr.shape)[ok] * dist / kr
    return out


PHI0 = np.pi / 4


def group_curve(freqs, tg, u_ref):
    """The group-time curve of a phase-matched filter -> (frequencies, times): the measured times tg [nf] (NaN where
    none), and beyond the first and the last of them the reference's group times dist / u_ref scaled to meet them.  The
    Gaussian filters near the ends of a run reach frequencies that were not measured; with a constant time there, the
    dispersion left in the pulse turned its phase (c 1.4-1.9 % too slow at 2-3 wavelengths, one mode without noise)."""
    has = np.flatnonzero(np.isfinite(tg))
    lo, hi = has[0], has[-1]
    out = np.array(tg, float)
    out[:lo] = tg[lo] * u_ref[lo] / u_ref[:lo]
    out[hi + 1 :] = tg[hi] * u_ref[hi] / u_ref[hi + 1 :]
    use = np.isfinite(out)
    return freqs[use], out[use]


def _spectrum(sigs, fs, f_lo):
    """Zero-padded spectra of one-sided signals sigs [n, nt] -> (spectra [n, nf], frequencies [nf], FFT length)."""
    tapered, nfft = taper_end(sigs, fs, f_lo)
    return np.fft.rfft(tapered, n=nfft, axis=-1), np.fft.rfftfreq(nfft, 1 / fs), nfft


def _delay(f, curve):
    """Group times at the frequencies f (from 0) of a group-time curve (group_curve), interpolated in ln f."""
    return np.interp(np.log(np.maximum(f, f[1])), np.log(curve[0]), curve[1])


def _phase_of_delay(f, tg):
    """Psi(w) = integral of t_g dw from f = 0."""
    return 2 * np.pi * np.concatenate([[0.0], np.cumsum(0.5 * (tg[1:] + tg[:-1]) * np.diff(f))])


def matched_phase(sig, fs, ffine, curve, alpha, phi0=PHI0):
    """Phase travel times (cycle count 0) at ffine of the one-sided signals sig [n, nt] (t = 0 first), with the
    phase-matched filter of the group-time curve (group_curve) -> [n, nf].  alpha may be scalar or [len(ffine)]."""
    sig = np.atleast_2d(sig)
    X, f, _ = _spectrum(sig, fs, np.min(ffine))
    psi = _phase_of_delay(f, _delay(f, curve))
    psi_c = np.interp(ffine, f, psi)
    tp = np.full((len(sig), len(ffine)), np.nan)
    alphas = np.broadcast_to(np.asarray(alpha, float), (len(ffine),))
    df = f[1]
    for k, (fc, a) in enumerate(zip(ffine, alphas)):
        half = np.sqrt(20.0 / a)  # the Gaussian is below 2e-9 beyond
        i0, i1 = max(1, int(fc * (1 - half) / df)), min(len(f), int(fc * (1 + half) / df) + 2)
        g = np.exp(-a * ((f[i0:i1] - fc) / fc) ** 2)
        weighted = X[:, i0:i1] * g
        # Preserve the original multiplication and summation order for
        # phase travel times used by the tomographic residual test.
        weighted *= np.exp(1j * (psi[i0:i1] - psi_c[k]))
        z = np.sum(weighted, axis=-1)
        ok = z != 0
        tp[ok, k] = -(np.angle(z[ok]) - phi0) / (2 * np.pi * fc)
    return tp


def phase_match_isolate(sigs, fs, f_lo, f_hi, curve, alpha_lo, alpha_hi, fsnr=0.2, fmatch=1.0):
    """Two-pass AFTAN phase-matched time-domain isolation (Levshin & Ritzwoller 2001).

    Equalizes the dispersion on sigs [n, nt] (row 0: full stack, rows 1:: jackknife subsets) with the group-time curve
    (group_curve) of the run f_lo-f_hi,
    isolates the collapsed fundamental-mode pulse around tg0 in the time domain with a scale-invariant tgauss
    window derived from row 0, and reverses the phase equalization.  The frequency-domain flat-top window covers
    [f_lo - margin_lo, f_hi + margin_hi] with cosine roll-off strictly outside so pass-2 instantaneous
    frequencies at the band edges do not shrink inward.
    """
    sigs = np.atleast_2d(sigs)
    nt = sigs.shape[-1]
    X, f, nfft = _spectrum(sigs, fs, f_lo)
    df = f[1]
    f0 = np.sqrt(f_lo * f_hi)
    tg0 = float(np.interp(np.log(f0), np.log(curve[0]), curve[1]))
    psi = _phase_of_delay(f, _delay(f, curve) - tg0)
    psi -= float(np.interp(f0, f, psi))

    margin_lo = f_lo * np.sqrt(0.5 / alpha_lo)
    margin_hi = f_hi * np.sqrt(0.5 / alpha_hi)
    w_lo = max(8 * df, 0.5 * margin_lo)
    w_hi = max(8 * df, 0.5 * margin_hi)
    f2 = max(df, f_lo - margin_lo)
    f1 = max(0.0, f2 - w_lo)
    f3 = min(f[-1], f_hi + margin_hi)
    f4 = min(f[-1], f3 + w_hi)
    amp = np.ones_like(f)
    if f2 > f1:
        m = (f >= f1) & (f < f2)
        amp[m] = 0.5 * (1.0 - np.cos(np.pi * (f[m] - f1) / (f2 - f1)))
    amp[f < f1] = 0.0
    if f4 > f3:
        m = (f > f3) & (f <= f4)
        amp[m] = 0.5 * (1.0 + np.cos(np.pi * (f[m] - f3) / (f4 - f3)))
    amp[f > f4] = 0.0

    nf_r = len(f)
    Z = np.zeros((len(sigs), nfft), np.complex128)
    Z[:, 1 : nf_r - 1] = 2.0 * X[:, 1:-1] * amp[None, 1:-1] * np.exp(1j * psi[None, 1:-1])
    Z[:, 0] = X[:, 0] * amp[0]
    Z[:, nf_r - 1] = X[:, -1] * amp[-1] * np.exp(1j * psi[-1])
    eq = np.fft.ifft(Z, axis=-1, out=Z)
    env = np.abs(eq[0, :nt])

    bw = max(f_hi - f_lo, 0.5 * f0)
    min_half_s = max(1.0 / bw, 0.5 / f0)
    srch_s = min(0.15 * tg0, max(1.5 / f0, 1.5 / bw))
    i0 = max(1, int(np.floor((tg0 - srch_s) * fs)))
    i1 = min(nt - 2, int(np.ceil((tg0 + srch_s) * fs)))
    ism = i0 + int(np.argmax(env[i0 : i1 + 1])) if i1 >= i0 else int(np.clip(round(tg0 * fs), 1, nt - 2))
    sm = float(env[ism])
    if sm <= 0:
        return sigs.copy()

    min_samp = max(2, int(round(min_half_s * fs)))
    left_mins = [
        i
        for i in range(ism - 1, 0, -1)
        if env[i] <= env[i - 1] and env[i] <= env[i + 1] and (env[i] < env[i - 1] or env[i] < env[i + 1])
    ]
    right_mins = [
        i
        for i in range(ism + 1, nt - 1)
        if env[i] <= env[i - 1] and env[i] <= env[i + 1] and (env[i] < env[i - 1] or env[i] < env[i + 1])
    ]
    nnnl = nnl = 0
    for idx_m, pos in enumerate(left_mins):
        if ism - pos >= min_samp and env[pos] < fsnr * sm:
            nnnl = pos
            nnl = left_mins[idx_m + 1] if idx_m + 1 < len(left_mins) else 0
            break
    nnr = nnnr = 0
    for idx_m, pos in enumerate(right_mins):
        if pos - ism >= min_samp and env[pos] < fsnr * sm:
            nnr = pos
            nnnr = right_mins[idx_m + 1] if idx_m + 1 < len(right_mins) else nt - 1
            break
    if nnnl > 0 and nnr > 0:
        nn = min(ism - nnnl, nnr - ism)
        nnn = max(min(nnnl - nnl, nnnr - nnr), min_samp)
    elif nnnl > 0:
        nn, nnn = ism - nnnl, max(nnnl - nnl, min_samp)
    elif nnr > 0:
        nn, nnn = nnr - ism, max(nnnr - nnr, min_samp)
    else:
        nn, nnn = int(round(1.5 * min_samp)), min_samp

    nn_e = int(round(nn * fmatch))
    sigma = max(float(min_samp), nnn * fmatch)
    idx = np.arange(nt)
    win_t = np.ones(nt)
    left_edge = max(0, ism - nn_e)
    right_edge = min(nt - 1, ism + nn_e)
    if left_edge > 0:
        win_t[:left_edge] = np.exp(-0.5 * ((idx[:left_edge] - left_edge) / sigma) ** 2)
    if right_edge < nt - 1:
        win_t[right_edge + 1 :] = np.exp(-0.5 * ((idx[right_edge + 1 :] - right_edge) / sigma) ** 2)

    eq_win = np.zeros((len(sigs), nfft), np.complex128)
    eq_win[:, :nt] = eq[:, :nt] * win_t[None, :]
    Z_back = np.fft.fft(eq_win, axis=-1, out=eq_win)
    X_clean = np.zeros((len(sigs), nf_r), np.complex128)
    X_clean[:, 1:-1] = 0.5 * Z_back[:, 1 : nf_r - 1] * np.exp(-1j * psi[None, 1:-1])
    X_clean[:, 0] = np.real(Z_back[:, 0])
    X_clean[:, -1] = np.real(Z_back[:, nf_r - 1] * np.exp(-1j * psi[-1]))
    return np.fft.irfft(X_clean, n=nfft, axis=-1)[:, :nt]


def group_arrival(env, fs, dist, u_ref, window):
    """Envelope maximum inside the group window -> (t_g, index) or (nan, -1) when the maximum is on its edge."""
    t0, t1 = dist / ((1 + window) * u_ref), dist / ((1 - window) * u_ref)
    i0, i1 = int(np.floor(t0 * fs)), min(env.size - 1, int(np.ceil(t1 * fs)))
    if i1 - i0 < 2:
        return np.nan, -1
    j = i0 + int(np.argmax(env[i0 : i1 + 1]))
    if j <= i0 or j >= i1:
        return np.nan, -1
    y0, y1, y2 = env[j - 1], env[j], env[j + 1]
    den = y0 - 2 * y1 + y2
    frac = 0.5 * (y0 - y2) / den if den < 0 else 0.0
    return (j + frac) / fs, j


def instantaneous_frequency(an, j, fs, frac=0.0):
    """Instantaneous frequency (Hz) of a narrow-band analytic signal at sample j + frac: linear interpolation of the
    two one-sample phase steps around j, each unwrapped to (-pi, pi] (AFTAN's fmax, unambiguous up to fs / 2)."""
    d1 = np.angle(an[j] * np.conj(an[j - 1]))
    d2 = np.angle(an[j + 1] * np.conj(an[j]))
    return float(0.5 * (d1 + d2) + frac * (d2 - d1)) * fs / (2 * np.pi)


def _valid_inst_freq(fi, fc, alpha):
    """True when instantaneous frequency fi is positive and within the Gaussian filter passband around fc."""
    return bool(np.isfinite(fi) and fi > 0 and abs(fi / fc - 1.0) <= min(0.5, np.sqrt(2.0 / alpha)))


def group_times(freqs, f_inst, tg):
    """Group times measured at the instantaneous frequencies f_inst, interpolated in ln f onto freqs within each run
    of consecutive arrivals (never across a gap, never beyond the run) -> [nf], NaN where not covered."""
    out = np.full(len(freqs), np.nan)
    ok = np.isfinite(tg) & np.isfinite(f_inst) & (f_inst > 0)
    for k0, k1 in runs_of(ok):
        if k1 - k0 < 2:
            continue
        fi, t = f_inst[k0:k1], tg[k0:k1]
        o = np.argsort(fi)
        fi, t = fi[o], t[o]
        inside = np.zeros(len(freqs), bool)  # within this run, as the measurement frequencies it was measured at
        inside[k0:k1] = (freqs[k0:k1] >= fi[0]) & (freqs[k0:k1] <= fi[-1])
        out[inside] = np.interp(np.log(freqs[inside]), np.log(fi), t)
    return out


def dp_group_arrivals(
    an,
    fs,
    dist,
    freqs,
    alphas,
    u_ref,
    mask,
    window,
    *,
    ref_penalty=2.0,
    step_weight=10.0,
    rise_weight=4.0,
    slow_factor=0.5,
):
    """Track a continuous group-arrival ridge across frequencies via dynamic programming.

    Searches interior envelope maxima inside an asymmetric corridor around u_ref (wider on the slow side for
    sedimentary basins) and scores paths by amplitude, proximity to +-window of u_ref, and log-velocity continuity.
    Returns (tg, f_inst, j_out) of length len(freqs).
    """
    nf, nt = an.shape[0], an.shape[1]
    env = np.abs(an)
    cands = [[] for _ in range(nf)]
    for k in np.where(mask)[0]:
        if not np.isfinite(u_ref[k]) or u_ref[k] <= 0:
            continue
        t_lo = dist / ((1.0 + window) * u_ref[k])
        t_hi = dist / (max(slow_factor, 1.0 - 2.0 * window) * u_ref[k])
        i0 = max(1, int(np.floor(t_lo * fs)))
        i1 = min(nt - 2, int(np.ceil(t_hi * fs)))
        if i1 - i0 < 2:
            continue
        pks = find_peaks(env[k, i0 : i1 + 1])[0] + i0
        if not pks.size:
            continue
        if pks.size > 6:
            pks = pks[np.argsort(env[k, pks])[::-1][:6]]
        max_pk = float(env[k, pks].max())
        vp = []
        for j in pks:
            y0, y1, y2 = env[k, j - 1], env[k, j], env[k, j + 1]
            den = y0 - 2 * y1 + y2
            frac = 0.5 * (y0 - y2) / den if den < 0 else 0.0
            t_pk = (j + frac) / fs
            if abs((dist / t_pk) / u_ref[k] - 1.0) > window and env[k, j] < 0.25 * max_pk:
                continue
            fi = instantaneous_frequency(an[k], j, fs, frac)
            if _valid_inst_freq(fi, freqs[k], alphas[k]):
                vp.append((int(j), t_pk, fi, float(env[k, j])))
        cands[k] = vp

    tg = np.full(nf, np.nan)
    fi_out = np.full(nf, np.nan)
    j_out = np.full(nf, -1, int)
    for start, end in runs_of([len(c) > 0 for c in cands]):
        back, prev = [], None
        for k in range(start, end):
            ck = cands[k]
            amps = np.array([x[3] for x in ck])
            us = dist / np.array([x[1] for x in ck])
            rel_dev = np.abs(us / u_ref[k] - 1.0)
            score = amps / (amps.max() + 1e-30) - ref_penalty * np.maximum(rel_dev - window, 0.0) ** 2
            if prev is not None:
                prev_us = np.array([dist / x[1] for x in cands[k - 1]])
                dlnu = np.log(us[:, None] / prev_us[None, :])
                paths = prev[None, :] - step_weight * dlnu**2 - rise_weight * np.maximum(dlnu, 0.0) ** 2
                back.append(np.argmax(paths, axis=1))
                score = score + paths[np.arange(len(ck)), back[-1]]
            prev = score
        best = int(np.argmax(prev))
        for k in range(end - 1, start - 1, -1):
            j_out[k], tg[k], fi_out[k], _ = cands[k][best]
            if k > start:
                best = back.pop()[best]
    return tg, fi_out, j_out


def arrivals(an, fs, dist, u_ref, window, ks, freqs=None, alphas=None):
    """Group times and instantaneous frequencies at the filter indices ks of one analytic bank [nf, nt]."""
    tg, fi = np.full(an.shape[0], np.nan), np.full(an.shape[0], np.nan)
    env = np.abs(an)
    for k in ks:
        t, j = group_arrival(env[k], fs, dist, u_ref[k], window)
        if j > 0:
            f_val = instantaneous_frequency(an[k], j, fs, t * fs - j)
            if freqs is not None and alphas is not None and not _valid_inst_freq(f_val, freqs[k], alphas[k]):
                continue
            tg[k], fi[k] = t, f_val
    return tg, fi


def track(tp0, ffine, tg, dist, c_ref, slip):
    """Cycle count at ffine[0] from the reference, then followed upwards -> phase travel times (NaN after a slip)."""
    T = 1.0 / ffine
    om = 2 * np.pi * ffine
    tp = np.full(len(ffine), np.nan)
    tp[0] = tp0[0] + np.round((dist / c_ref - tp0[0]) / T[0]) * T[0]
    for k in range(1, len(ffine)):
        pred = (om[k - 1] * tp[k - 1] + 0.5 * (tg[k] + tg[k - 1]) * (om[k] - om[k - 1])) / om[k]
        cand = tp0[k] + np.round((pred - tp0[k]) / T[k]) * T[k]
        if abs(cand - pred) > slip * T[k]:
            break
        tp[k] = cand
    return tp


def noise_window(nt, fs, t_end, f_lo):
    """Samples of the noise of the SNR in a filtered branch of nt samples: after t_end (s), at least the last 15 % of
    the branch, up to the cosine taper of analytic_bank (f_lo: its lowest frequency), which would lower the noise."""
    t = np.arange(nt) / fs
    t_free = t[nt - taper_samples(nt, fs, f_lo) - 1]
    return (t > min(t_end, 0.85 * t_free)) & (t <= t_free)


GROUP_BANK_BYTES = 64 * 1024**2  # filter-bank output of the delete-one-group signals held at a time per worker


def group_banks(signals, fs, freqs, alphas):
    """analytic_bank of the delete-one-group signals in batches of at most GROUP_BANK_BYTES -> (first index, bank)."""
    batch = max(1, GROUP_BANK_BYTES // (len(freqs) * signals.shape[-1] * 16))
    for start in range(0, len(signals), batch):
        yield start, analytic_bank(signals[start : start + batch], fs, freqs, alphas[None, :])


def subset_arrivals(signals, fs, dist, u_ref, window, ks, freqs, alphas):
    """Group arrivals of the delete-one-group signals; large batches consume one filter at a time."""
    nsub, nt = signals.shape
    tg = np.full((nsub, len(freqs)), np.nan)
    fi = np.full_like(tg, np.nan)
    # With only a few groups the scalar picker has less overhead than
    # setting up the arrays for the vectorized picker at every frequency.
    if nsub <= 8:
        for start, an in group_banks(signals, fs, freqs, alphas):
            for g, bank in enumerate(an, start=start):
                tg[g], fi[g] = arrivals(bank, fs, dist, u_ref, window, ks, freqs, alphas)
        return tg, fi
    batch = max(1, GROUP_BANK_BYTES // (len(freqs) * nt * 16))
    for start in range(0, nsub, batch):
        block = signals[start : start + batch]
        for k, an in analytic_filters(block, fs, freqs, alphas[None, :], ks):
            t0, t1 = dist / ((1 + window) * u_ref[k]), dist / ((1 - window) * u_ref[k])
            i0, i1 = int(np.floor(t0 * fs)), min(nt - 1, int(np.ceil(t1 * fs)))
            if i1 - i0 < 2:
                continue
            env = np.abs(an[:, i0 : i1 + 1])
            j = np.argmax(env, axis=1)
            rows = np.flatnonzero((j > 0) & (j < i1 - i0))
            j = j[rows]
            y0, y1, y2 = env[rows, j - 1], env[rows, j], env[rows, j + 1]
            den = y0 - 2 * y1 + y2
            frac = np.divide(0.5 * (y0 - y2), den, out=np.zeros_like(den), where=den < 0)
            j = j + i0
            t = (j + frac) / fs
            d1 = np.angle(an[rows, j] * np.conj(an[rows, j - 1]))
            d2 = np.angle(an[rows, j + 1] * np.conj(an[rows, j]))
            f = (0.5 * (d1 + d2) + (t * fs - j) * (d2 - d1)) * fs / (2 * np.pi)
            good = np.isfinite(f) & (f > 0) & (np.abs(f / freqs[k] - 1.0) <= min(0.5, np.sqrt(2.0 / alphas[k])))
            tg[start + rows[good], k] = t[good]
            fi[start + rows[good], k] = f[good]
    return tg, fi
