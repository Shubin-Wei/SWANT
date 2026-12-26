"""Two-station phase and group velocities of every pair (swant disp, with swant.reference).

For each pair of the stack, at the measurement frequencies f (the 1-2-5 grid of swant.signal.grid_freqs in the band):
  1. one-sided signal: with disp.branch = symmetric the average of the positive and the time-reversed negative lags
     (Bensen et al. 2007); with disp.branch = stronger the one of the two with the higher signal-to-noise ratio
     (branch_snr), chosen per pair on the stack and kept for its delete-one-group stacks (step 6), for noise that
     comes mostly from one side (Bensen et al. 2007; Yang & Ritzwoller 2008); it raises the signal-to-noise ratio,
     it does not remove the apparent speed-up 1 / cos(theta) of noise arriving at an angle theta to the path;
  2. narrow-band analytic signals, Gaussian filters exp(-alpha ((f' - f) / f)^2) (FTAN; Levshin & Ritzwoller 2001),
     alpha from the distance and optionally the path length in wavelengths (alpha_for_freqs);
  3. group arrival t_g: the envelope maximum between dist / ((1 + w) U_ref) and dist / ((1 - w) U_ref), w =
     disp.group_window, U_ref the reference group velocity; a maximum on the edge of this window is no arrival;
     signal-to-noise ratio: the envelope at t_g over the rms of the filtered signal after the window (two periods
     after its end to the end of the lag window before the taper of the filter bank (one
     period of the lowest frequency, at least 1 s), at least the last 15 %);
     group velocity: t_g belongs to the instantaneous frequency of the filtered signal at the arrival, not to the
     centre of the filter (Levshin et al. 1972; Bensen et al. 2007); within each run of consecutive arrivals the
     group times are interpolated (in ln f) from the instantaneous frequencies back onto the measurement
     frequencies of that run only, U = dist / t_g; a frequency whose own arrival failed stays rejected;
  4. phase by the phase-matched filter (Herrin & Goforth 1977; FTAN): the spectrum is multiplied by exp(i Psi),
     Psi(w) = integral of t_g dw, which takes the dispersion out of the arrival, and the Gaussian-weighted sum
     around f gives its phase Phi(f); the phase travel time t_p = -(Phi - pi/4) / (2 pi f) + N / f, where pi/4 is
     the far-field phase of the 2-D Green's function in the correlation (Lin et al. 2008) and N the cycle count;
     t_g here and in step 5 is the group-time curve of step 3, at the instantaneous frequencies, as AFTAN builds
     the filter from the measured group-velocity curve (the envelope maxima at the filter centres are off by up to
     a period where the dispersion is steep, and turn the phase by up to half a cycle there), and go on beyond the
     ends of the run with the shape of the reference (group_curve);
  5. cycle count: at the lowest frequency of each run of usable frequencies, the N that brings dist / t_p closest to
     the reference; this is unambiguous when the reference is within half a branch spacing, i.e. when the path is
     at most 1 / (2 e) wavelengths long for a reference error e (disp.reference_error) (first order in e: for a
     truth e slower the strict bound is (1 - e) / (2 e); on the synthetic tests the runs starting between the two
     were as accurate as the others and constrained the shallowest layers); then N is followed to the
     next frequency with the measured group delay, w_k t_k = w_(k-1) t_(k-1) + (t_g,k + t_g,k-1) / 2 (w_k - w_(k-1))
     (AFTAN), on a grid four times finer than the measurement grid; a jump of more than disp.slip_cycles of a cycle
     ends the run, and so does a group velocity implied by c that is off the measured U (implied_u_check);
  6. error: delete-one-group jackknife over the sub-stacks of the cc step (each sub-stack left out in turn; Efron &
     Stein 1981), sigma^2 = (g - 1) / g sum (c_i - mean)^2 for groups of equal weight, the unequal-group form of
     Busing et al. (1999) otherwise (jackknife_sigma), for c and for U; it measures the repeatability over time only;
  7. quality control (every threshold in disp), for c and U separately: SNR >= snr_min; path >= min_wavelengths
     wavelengths for c (Luo et al. 2015; of the reference before the measurement, then of the measured c),
     group_min_wavelengths of the reference for U (Bensen et al. 2007); sigma <= max_jackknife_rel x the velocity; then of
     the accepted frequencies the longest consecutive run, at least min_points long, is the pair's curve (one segment
     per pair, as the manual of EGFAnalysisTimeFreq advises).  The cycle count and the phase tracking concern c
     only; U needs no cycle count.
  8. spatial consistency of c: a smooth phase-slowness map per frequency, then rejection of travel-time residuals
     more than three robust standard deviations from their median (Bensen et al. 2008; swant.disp_qc).
Love waves (data.wave: love) are measured in the same way on the transverse correlations, which have the far field of
the vertical ones (Lin et al. 2008); only the finite-distance correction of the phase differs (ftan.hankel_correct).
Every rejected value keeps its reasons (REASONS, a bit mask): reason for c, reason_u for U.
"""

from typing import NamedTuple

import numpy as np

from .ftan import (
    alpha_for_freqs,
    arrivals,
    dp_group_arrivals,
    group_banks,
    group_curve,
    group_times,
    hankel_correct,
    matched_phase,
    noise_window,
    phase_match_isolate,
    track,
)
from .signal import analytic_bank, runs_of

FINE = 4  # phase tracked on a grid FINE times denser than the measurement grid
IMPLIED_U_TOL = 0.3  # a run of c ends where c / (1 - d ln c / d ln f) is off the measured U by more than this fraction
REASONS = {
    "no_data": 1,
    "no_reference": 2,
    "path_short": 4,
    "no_arrival": 8,
    "snr": 16,
    "cycle_ambiguous": 32,
    "phase_slip": 64,
    "jackknife": 128,
    "short_run": 256,
    "not_longest_run": 512,
    "tomographic_residual": 1024,
    "source_direction": 2048,
}


def one_run(ok, snr, min_points, reason):
    """Keep the longest run of ok (at least min_points); mark the others in reason."""
    R = REASONS
    runs = [(k0, k1) for k0, k1 in runs_of(ok) if k1 - k0 >= min_points]
    for k0, k1 in runs_of(ok):
        if k1 - k0 < min_points:
            reason[k0:k1] |= R["short_run"]
    if len(runs) > 1:  # the longest; of equally long ones the higher mean SNR (frequencies without an SNR: 0)
        best = max(runs, key=lambda r: (r[1] - r[0], np.nan_to_num(snr[r[0] : r[1]]).mean()))
        for k0, k1 in runs:
            if (k0, k1) != best:
                reason[k0:k1] |= R["not_longest_run"]


def jackknife_sigma(values, estimate, shares=None):
    """Delete-one-group jackknife standard deviation of `estimate` from the values without each group, values [g, n].

    shares [g]: the fraction of the stack's weight each left-out group carried (None: equal groups, the usual
    (g-1)/g sum (v_i - mean)^2).  Unequal groups (days of different length, robust weights): Busing, Meijer & van der
    Leeden (1999, Stat. Comput. 9, 3-8), with h_i = 1/p_i the pseudovalues q_i = h_i e - (h_i - 1) v_i, their mean
    e_J = sum p_i q_i, and sigma^2 = (1/g) sum (q_i - e_J)^2 / (h_i - 1); for equal shares it is the usual formula."""
    g = len(values)
    if shares is None:
        return np.sqrt((g - 1) / g * np.sum((values - values.mean(axis=0)) ** 2, axis=0))
    p = np.asarray(shares, np.float64)[:, None]
    h1 = (1 - p) / p  # h_i - 1
    d = estimate - values
    dev = h1 * d - np.sum((1 - p) * d, axis=0)  # q_i - e_J
    return np.sqrt(np.mean(dev**2 / h1, axis=0))


class _Pair(NamedTuple):
    """What the steps of one measurement share (arguments of measure_pair)."""

    dist: float
    fs: float
    freqs: np.ndarray
    c_ref: np.ndarray
    u_ref: np.ndarray
    p: dict
    shares: np.ndarray | None


def measure_pair(sym, subsets, dist, fs, freqs, c_ref, u_ref, p, shares=None, each=False):
    """One pair.  sym: one-sided signal of the stack (symmetric component or one branch, one_sided); subsets: those
    of the delete-one-group stacks [g, nt]; shares: the fraction of the stack's weight in each left-out group (None:
    equal, jackknife_sigma); p: the disp settings.  -> dict of arrays over freqs: c, sigma, reason (phase), u, u_sigma, reason_u
    (group), snr; with each, in place of sigma, subset_c [g, nf]: c of every subset through the filters of sym, on its
    cycle."""
    pair = _Pair(dist, fs, freqs, c_ref, u_ref, p, shares)
    out = empty_result(len(freqs))
    if each:
        out["subset_c"] = np.full((len(subsets), len(freqs)), np.nan)
    sigs = np.vstack([sym[None, :], subsets]) if len(subsets) else sym[None, :]
    usable, tg, tgu, alphas, isolated = _arrivals(out, pair, sigs)
    for k0, k1 in runs_of(usable):
        _phase(out, pair, isolated.get((k0, k1), sigs), k0, k1, tg, tgu, alphas)
    _phase_quality(out, pair)
    if p["group_min_wavelengths"] < p["min_wavelengths"]:  # U down to its own shortest path; c does not depend on it
        own = empty_result(len(freqs))
        _arrivals(own, pair._replace(p={**p, "min_wavelengths": p["group_min_wavelengths"]}), sigs)
        out.update({k: own[k] for k in ("u", "u_sigma", "reason_u")})
        out["snr"] = np.where(np.isfinite(out["snr"]), out["snr"], own["snr"])
    return out


def _arrivals(out, pair, sigs):
    """Steps 2 and 3, and U with its quality control, from the signals sigs (stack first) at the frequencies where the
    path has min_wavelengths -> (usable frequencies, group times at the filter centres, those of step 3, filter widths,
    {run: isolated signals})."""
    p = pair.p
    alphas = alpha_for_freqs(pair.dist, pair.freqs, pair.c_ref, p.get("alpha_mode", "wavelength"))
    tg, f_inst = _stack_arrivals(out, pair, sigs[0], alphas)
    usable = out["reason"] == 0
    isolated = {}
    if p.get("phase_match_isolate", True):
        tg, f_inst, alphas, isolated = _isolate(pair, sigs, usable, tg, f_inst, alphas)
    tgu = _group(out, pair, sigs[1:], tg, f_inst, usable, alphas, isolated)
    return usable, tg, tgu, alphas, isolated


def _stack_arrivals(out, pair, sym, alphas):
    """Steps 2 and 3: the group arrivals of the stack and their signal-to-noise ratio, into out["snr"] and
    out["reason"] -> (group times, instantaneous frequencies)."""
    dist, fs, freqs, c_ref, u_ref, p, _ = pair
    R = REASONS
    have_ref = np.isfinite(c_ref) & np.isfinite(u_ref)
    out["reason"][~have_ref] |= R["no_reference"]
    short = dist < p["min_wavelengths"] * c_ref / freqs
    out["reason"][have_ref & short] |= R["path_short"]
    measurable = have_ref & ~short
    an = analytic_bank(sym[None, :], fs, freqs, alphas)[0]
    tg, f_inst, j_arr = dp_group_arrivals(an, fs, dist, freqs, alphas, u_ref, measurable, p["group_window"])
    for k in np.where(measurable)[0]:
        j = j_arr[k]
        if j < 0:
            out["reason"][k] |= R["no_arrival"]
            continue
        t_end = max(dist / ((1 - p["group_window"]) * u_ref[k]), tg[k]) + 2.0 / freqs[k]
        noise = np.sqrt(np.mean(np.real(an[k, noise_window(sym.size, fs, t_end, np.min(freqs))]) ** 2)) + 1e-30
        out["snr"][k] = np.abs(an[k, j]) / noise
        if out["snr"][k] < p["snr_min"]:
            out["reason"][k] |= R["snr"]
    return tg, f_inst


def _isolate(pair, sigs, usable, tg, f_inst, alphas):
    """Each run of usable frequencies isolated in time (phase_match_isolate) and its arrivals measured again ->
    (group times, instantaneous frequencies, filter widths of the second pass, {run: isolated signals})."""
    dist, fs, freqs, c_ref, u_ref, p, _ = pair
    tg2, fi2, isolated = tg.copy(), f_inst.copy(), {}
    # A narrower second bank resolves variation with frequency after time isolation.
    alphas2 = alpha_for_freqs(dist, freqs, c_ref, p.get("alpha_mode", "wavelength"), isolated=True)
    tgu = group_times(freqs, np.where(usable, f_inst, np.nan), np.where(usable, tg, np.nan))
    for k0, k1 in runs_of(usable):
        if k1 - k0 < 2:
            continue
        run = slice(k0, k1)
        tg_run = np.full(len(freqs), np.nan)
        tg_run[run] = (tgu if np.isfinite(tgu[run]).sum() >= 2 else tg)[run]
        measured = freqs[np.isfinite(tg_run)]
        if len(measured) < 2:
            continue
        curve = group_curve(freqs, tg_run, u_ref)
        iso = phase_match_isolate(sigs, fs, measured[0], measured[-1], curve, alphas[k0], alphas[k1 - 1])
        isolated[(k0, k1)] = iso
        an = analytic_bank(iso[0:1], fs, freqs[run], alphas2[run])[0]
        t, f, _ = dp_group_arrivals(
            an, fs, dist, freqs[run], alphas2[run], u_ref[run], np.ones(k1 - k0, dtype=bool), p["group_window"]
        )
        valid = np.isfinite(t)
        tg2[run][valid] = t[valid]
        fi2[run][valid] = f[valid]
    return tg2, fi2, alphas2, isolated


def _phase(out, pair, sigs, k0, k1, tg, tgu, alphas):
    """Steps 4 to 6 for the run k0:k1 of usable frequencies: phase velocity and its jackknife error, into out["c"],
    out["sigma"] and out["reason"].  sigs: the signals of the run (stack first); tg: the group times at the filter
    centres; tgu: those of step 3."""
    dist, fs, freqs, c_ref, u_ref, p, shares = pair
    R, reason = REASONS, out["reason"]
    if k1 - k0 < p["min_points"]:
        reason[k0:k1] |= R["short_run"]
        return
    covered = np.flatnonzero(np.isfinite(tgu[k0:k1]))
    if covered.size < 2:
        reason[k0:k1] |= R["no_arrival"]
        return
    e0 = k0 + max(0, int(covered[0]) - 1)
    e1 = k0 + min(k1 - k0, int(covered[-1]) + 2)
    reason[k0:e0] |= R["no_arrival"]
    reason[e1:k1] |= R["no_arrival"]
    n = e1 - e0
    if n < p["min_points"]:
        reason[e0:e1] |= R["short_run"]
        return
    tg_anchor = tgu[e0] if np.isfinite(tgu[e0]) else tg[e0]
    u_dev = abs((dist / tg_anchor) / u_ref[e0] - 1.0) if (np.isfinite(tg_anchor) and tg_anchor > 0) else np.inf
    if u_dev > p["group_window"] or dist * freqs[e0] / c_ref[e0] > 1.0 / (2.0 * p["reference_error"]):
        reason[e0:e1] |= R["cycle_ambiguous"]
        return
    # FINE - 1 frequencies, evenly in ln f, between neighbouring measurement frequencies
    ffine = np.exp(np.interp(np.arange((n - 1) * FINE + 1) / FINE, np.arange(n), np.log(freqs[e0:e1])))
    tg_run = np.full(len(freqs), np.nan)
    tg_run[e0:e1] = tgu[e0:e1]
    curve = group_curve(freqs, tg_run, u_ref)
    tgf = np.interp(np.log(ffine), np.log(curve[0]), curve[1])
    afine = np.interp(np.log(ffine), np.log(freqs[e0:e1]), alphas[e0:e1])
    tp0 = matched_phase(sigs, fs, ffine, curve, afine)
    tp = track(tp0[0], ffine, tgf, dist, c_ref[e0], p["slip_cycles"])
    at = np.arange(n) * FINE  # the measurement frequencies on the fine grid
    c = hankel_correct(dist / tp[at], freqs[e0:e1], dist, love=p.get("love", False))
    reason[e0:e1][~np.isfinite(c)] |= R["phase_slip"]
    out["c"][e0:e1] = c
    if len(sigs) > 3 or "subset_c" in out:
        T = 1.0 / ffine[at]
        tj = tp0[1:, at]
        tj = tj + np.round((tp[at][None, :] - tj) / T) * T  # each delete-one-group value on the stack's cycle
        cj = hankel_correct(dist / tj, freqs[e0:e1][None, :], dist, love=p.get("love", False))
        if "subset_c" in out:
            out["subset_c"][:, e0:e1] = cj
        else:
            out["sigma"][e0:e1] = jackknife_sigma(cj, c, shares)


def _phase_quality(out, pair):
    """Step 7 for c, into out["reason"]."""
    freqs, p, R, reason = pair.freqs, pair.p, REASONS, out["reason"]
    ok = accepted(reason, out["c"])
    with np.errstate(invalid="ignore"):
        reason[ok & (pair.dist < p["min_wavelengths"] * out["c"] / freqs)] |= R["path_short"]
    implied_u_check(out, freqs)
    if p["max_jackknife_rel"] is not None:
        ok = accepted(reason, out["c"])
        with np.errstate(invalid="ignore"):
            reason[ok & ~(out["sigma"] <= p["max_jackknife_rel"] * out["c"])] |= R["jackknife"]
        # Do not carry the tracked cycle count across a jackknife-unstable frequency.
        for k0, k1 in runs_of(np.isfinite(out["c"])):
            jk = (reason[k0:k1] & R["jackknife"]) > 0
            if jk.any():
                reason[k0 + int(np.argmax(jk)) : k1] |= R["jackknife"]
    one_run(accepted(reason, out["c"]), out["snr"], p["min_points"], reason)


def implied_u_check(out, freqs):
    """A cycle slip within a run bends c: the group velocity it implies, c / (1 - d ln c / d ln f) (Bensen et al. 2007,
    eq. 7), leaves the measured U.  Each run of accepted c is rejected (phase_slip) from the first frequency where the
    two differ by more than IMPLIED_U_TOL (the consistency check of ftan-ambient-noise-picking); where U is missing
    nothing is tested."""
    ok = np.isfinite(out["c"]) & (out["reason"] == 0)
    for k0, k1 in runs_of(ok):
        if k1 - k0 >= 3:
            c = out["c"][k0:k1]
            with np.errstate(divide="ignore", invalid="ignore"):
                bad = (
                    np.abs(c / (1 - np.gradient(np.log(c), np.log(freqs[k0:k1]))) / out["u"][k0:k1] - 1) > IMPLIED_U_TOL
                )
            if bad.any():
                out["reason"][k0 + np.argmax(bad) : k1] |= REASONS["phase_slip"]


def empty_result(nf, reason=0):
    return dict(
        c=np.full(nf, np.nan),
        sigma=np.full(nf, np.nan),
        reason=np.full(nf, reason, np.int32),
        u=np.full(nf, np.nan),
        u_sigma=np.full(nf, np.nan),
        reason_u=np.full(nf, reason, np.int32),
        snr=np.full(nf, np.nan),
        side=0,
    )


def _group(out, pair, subsets, tg, f_inst, usable, alphas, isolated):
    """Group velocity U and its quality control (step 3 and 7 for U), into out["u"], out["u_sigma"],
    out["reason_u"] -> the group times at freqs (from the instantaneous frequencies; NaN where not covered)."""
    dist, fs, freqs, c_ref, u_ref, p, shares = pair
    R = REASONS
    reason = out["reason"].copy()  # the reasons common to c and U so far
    tgc = np.where(usable, tg, np.nan)
    tgu = group_times(freqs, np.where(usable, f_inst, np.nan), tgc)
    covered = np.isfinite(tgu)
    # a frequency of a run that its instantaneous frequencies do not reach has no group time; one whose own arrival
    # failed (SNR, none in the window) is rejected already (interpolated from its neighbours, such values were off by
    # 6.5 % in the median on the benchmark's line with structures, the others by 2.5 %)
    reason[~covered & (reason == 0)] |= R["no_arrival"]
    reason[dist < p["group_min_wavelengths"] * c_ref / freqs] |= R["path_short"]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = dist / tgu
    out["u"] = u
    if len(subsets) >= 3 and covered.any():
        nsub = len(subsets)
        tj_all = np.full((nsub, len(freqs)), np.nan)
        fj_all = np.full((nsub, len(freqs)), np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            u_jk = np.where(np.isfinite(tg) & (tg > 0), dist / tg, u_ref)
        runs = {run: sigs[1:] for run, sigs in isolated.items()} or {(0, len(freqs)): subsets}
        for (k0, k1), sigs in runs.items():
            run = slice(k0, k1)
            ks = np.where(usable[run])[0]
            for g0, an in group_banks(sigs, fs, freqs[run], alphas[run]):
                for g, bank in enumerate(an, start=g0):
                    tj_all[g, run], fj_all[g, run] = arrivals(
                        bank, fs, dist, u_jk[run], p["group_window"], ks, freqs[run], alphas[run]
                    )
                del bank, an  # free this batch before the next one is made
        uj = np.empty((nsub, len(freqs)))
        for g in range(nsub):
            with np.errstate(divide="ignore", invalid="ignore"):
                uj[g] = dist / group_times(freqs, fj_all[g], tj_all[g])
        with np.errstate(invalid="ignore"):
            out["u_sigma"] = jackknife_sigma(uj, u, shares)
    if p["max_jackknife_rel"] is not None:
        with np.errstate(invalid="ignore"):
            bad = covered & (reason == 0) & ~(out["u_sigma"] <= p["max_jackknife_rel"] * u)
        reason[bad] |= R["jackknife"]
    one_run(covered & (reason == 0), out["snr"], p["min_points"], reason)
    out["reason_u"] = reason
    return tgu


def accepted(reason, c):
    return (reason == 0) & np.isfinite(c)


def reason_counts(reason):
    return {k: int(((reason & v) > 0).sum()) for k, v in REASONS.items()}


def reason_names(mask):
    """The names of the reasons in one bit mask of measurements.h5 (reason, reason_u); [] for an accepted value."""
    return [k for k, v in REASONS.items() if int(mask) & v]
