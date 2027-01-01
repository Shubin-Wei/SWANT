"""Bias of the phase velocities by the first higher Rayleigh mode, taken off with synthetic correlations of a 3-D model
(swant disp, disp.higher_mode_model).

Where the first higher mode travels at nearly the group velocity of the fundamental mode, no filter separates the two, and
the phase of the arrival is that of their sum.  Gee & Jordan (1992; Gaherty 2004, section 2) put the
same filters on the data and on a synthetic seismogram that holds the interfering waves, and take the difference of
the two phases as the travel time against the synthetic: the interference and the bias of windowing and filtering are
in both.  Here the synthetic is the correlation of the two modes in even noise,

    C(f) = (J0(k0 r) + q J0(k1 r)) / (1 + q),    k = 2 pi f / c,  q the strength of the higher over the fundamental mode,

measured on every pair through the filters of its own measurement (dispersion.measure_pair, each): its phase time less
r / c0 is the bias, subtracted from the measured phase time.  Group velocities are not corrected: the strengths and the
slopes of c0 are not known well enough for it.

  1. c0, c1: the phase velocities of both modes in the columns of a 3-D model (swant inv's vs_model.csv), their
     slowness averaged along the straight path;
  2. levels: the model was inverted from biased velocities.  At every frequency the c0 of all pairs is multiplied by
     one factor, their c1 by another, and the two strengths are those that together fit the correlation spectra of
     all pairs best (levels); they, not the model, tell the lowest frequency with the higher mode;
  3. the bias is measured with these c0, then once more with each pair's own corrected c in place of c0.

Only frequencies where the higher mode is found (levels) are corrected.  Below the lowest of them the bias is that of the
edge of the mode, which differs from path to path.  The bias of a value is left undetermined, and the value as it was, where the path's c differs from that of the model by a
quarter of a cycle or more along the path: the phase between the modes is then not known either.  So are all values at a
frequency where fewer than SHARE of the paths are within it.  With an error of standard deviation s (radians) of the phase
between the modes, the bias, proportional to its sine, is taken off with a mean square error of 2 (1 - exp(-s^2 / 2)) times
the bias itself: less than 1, a gain, only for s^2 < 2 ln 2, where 82 % of normal errors are below pi / 2.
"""

import h5py
import numpy as np
from scipy.interpolate import CubicSpline, make_smoothing_spline
from scipy.special import j0

from . import fj, reference
from .correlate import band_taper
from .disp_pairs import one_sided
from .dispersion import accepted, measure_pair
from .noise_direction import without_gaps
from .periods import by_period, told, told_band
from .resources import limit_threads, processes
from .signal import branches, grid_freqs

SPAN, STEP = 0.2, 0.005  # of the factors on c0 and c1: +-20 %, wider than the bias, in steps of 0.5 %
FOLLOW = 0.05  # the factor on c1 changes by less from one frequency to the next (4-10 %)
MIN_PAIRS = 10  # as for the maps of disp_qc
PASSES = 2
SHARE = 0.82


def _two_modes(job):
    from .inversion.dsurf_overtone import two_modes

    return two_modes(*job)


def model_velocities(path, coords, freqs, n_cores=1, vp_vs=0.0):
    """-> c0, c1 [pair, frequency] along the paths, and whether the higher mode exists all along [pair, frequency]."""
    from .inversion.start_model import MINTHK

    lon, lat, (dep, cols), node = reference.model_columns(path)
    jobs = [(dep, col, MINTHK, 1 / freqs[::-1], vp_vs) for col in cols]
    c, has = (np.array(v)[..., ::-1] for v in zip(*reference.per_column(_two_modes, jobs, n_cores)))
    along = [reference.along_paths(S[node], lon, lat, coords) for S in (1 / c[:, 0], 1 / c[:, 1], has.astype(float))]
    return 1 / along[0], 1 / along[1], along[2] > 1 - 1e-9


def _vertex(v, k):
    """Position of the maximum of v next to its largest sample k: the parabola through three samples."""
    return k + 0.5 * (v[k - 1] - v[k + 1]) / (v[k - 1] - 2 * v[k] + v[k + 1])


def _median3(v):
    """Median with the two neighbours: a value that jumps at one frequency only is a wrong maximum of the fit."""
    w = np.pad(v, 1, "reflect")
    return np.median([w[:-2], v, w[2:]], axis=0)


def _smooth(freqs, s):
    """The group velocity follows from the slope of c: smoothing spline over ln f (generalised cross-validation)."""
    return make_smoothing_spline(np.log(freqs), _median3(s))(np.log(freqs))


def _gains(y, x, c0, c1, s):
    """Least squares of the spectra y [pair] at the phases x / c by the first mode alone and by both, for the factors s
    on c0 and c1 -> (sum of squares explained [s0], by both [s0, s1]; 0 where a strength is negative, q [s0, s1])."""
    B0, B1 = j0(x[:, None] / (c0[:, None] * s)), j0(x[:, None] / (c1[:, None] * s))
    p0, p1, y0, y1, cross = np.sum(B0**2, axis=0), np.sum(B1**2, axis=0), y @ B0, y @ B1, B0.T @ B1
    det = p0[:, None] * p1 - cross**2
    det[det < 1e-6 * p0[:, None] * p1] = np.inf  # the two modes at the same velocity
    a0, a1 = (p1 * y0[:, None] - cross * y1) / det, (p0[:, None] * y1 - cross * y0[:, None]) / det
    both = (a0 > 0) & (a1 > 0)
    return np.maximum(y0, 0) ** 2 / p0, np.where(both, a0 * y0[:, None] + a1 * y1, 0), a1 / np.where(both, a0, np.inf)


def _peak(gain, near):
    """Index of the largest value of gain within the rectangle `near` ((first, last + 1) per axis), or None when it lies
    on its edge."""
    part = gain[tuple(slice(*n) for n in near)]
    at = np.unravel_index(np.argmax(part), part.shape)
    inside = all(0 < i < n - 1 for i, n in zip(at, part.shape))
    return tuple(i + n[0] for i, n in zip(at, near)) if inside else None


def continued(c1, has, freqs):
    """c1 [pair, frequency] below the lowest frequency where the model has the higher mode along MIN_PAIRS paths, its
    cutoff: in place of the Vs of the half-space (model_velocities) the velocities at the cutoff, continued with their
    slope there over ln f.  The Vs of the half-space, which sets the cutoff, is the least certain part of the model."""
    k = int(np.argmax(has.sum(axis=0) >= MIN_PAIRS))
    on = has[:, k : k + 2].all(axis=1)
    if k in (0, len(freqs) - 1) or not on.any():
        return c1
    x = np.log(freqs)
    slope = np.median(np.log(c1[on, k + 1] / c1[on, k])) / (x[k + 1] - x[k])
    return np.c_[c1[:, [k]] * np.exp(slope * (x[:k] - x[k])), c1[:, k:]]


def levels(X, c0, c1, has, dist, freqs, measured):
    """The factors s0, s1 on c0 and c1 and the strength q of the higher mode [frequency] that fit the spectra X
    [pair, frequency] of the pairs more than one wavelength long best: linear least squares for the strengths at every
    pair of factors.  The higher mode is followed both ways from the frequency where it improves the fit most, of those
    where the model has it along MIN_PAIRS paths at least, its factor within FOLLOW of the one before, while the best
    factors lie inside the range, both strengths are positive and the Bayesian information criterion (Schwarz 1978)
    prefers it, also where the model does not have it (continued).
    Elsewhere q = 0 and s0 is measured [frequency], the median of the measured c over c0 (NaN: not measured).  A factor
    that is not known is that of the nearest frequencies."""
    s = 1 + np.arange(-round(SPAN / STEP), round(SPAN / STEP) + 1) * STEP
    s0, s1, q = np.array(measured), np.full(len(freqs), np.nan), np.zeros(len(freqs))
    fits, evidence = {}, np.zeros(len(freqs))
    for k, f in enumerate(freqs):
        g = dist * f > c0[:, k]
        if g.sum() < MIN_PAIRS:
            continue
        y = X[g, k]
        alone, both, ratio = _gains(y, 2 * np.pi * f * dist[g], c0[g, k], c1[g, k], s)
        fits[k] = both, ratio, y @ y - alone.max(), alone.max(), len(y)
        if has[g, k].sum() >= MIN_PAIRS and _peak(both, [(0, len(s))] * 2) is not None:
            evidence[k] = len(y) * np.log(fits[k][2] / (fits[k][2] + alone.max() - both.max()))
    first, reach, found = int(np.argmax(evidence)), round(FOLLOW / STEP), {}
    for way in (range(first, len(freqs)), range(first - 1, -1, -1)) if evidence.any() else ():
        for k in way:
            i = found[k - way.step][1] if found else None
            near = (0, len(s)) if i is None else (max(i - reach, 0), min(i + reach + 1, len(s)))
            at = _peak(fits[k][0], [(0, len(s)), near]) if k in fits else None
            if at is None:
                break
            both, ratio, left, alone, n = fits[k]
            if both[at] <= alone or n * np.log(left / (left + alone - both[at])) < 2 * np.log(n):  # two more unknowns
                break
            found[k] = at
            s0[k] = s[0] + _vertex(both[:, at[1]], at[0]) * STEP
            s1[k] = s[0] + _vertex(both[at[0]], at[1]) * STEP
            q[k] = ratio[at]
    s1 = without_gaps(s1) if np.isfinite(s1).any() else np.ones(len(freqs))
    q[q > 0] = _median3(q)[q > 0]
    return _smooth(freqs, without_gaps(s0)), _smooth(freqs, s1), q


def wavenumber(grid, c):
    """k(w) from c at the frequencies grid: a cubic spline."""
    w = 2 * np.pi * grid
    return CubicSpline(w, w / c)


G = {}


def _init(shared):
    G.update(shared)
    limit_threads(1)


def _bias(q, side, c_ref, u_ref, c0, c1):
    """Phase time (s) of the synthetic of pair q less that of its fundamental mode [frequency], through the filters of
    the pair's measurement; NaN where that has no value."""
    freqs, grid, fs, strength, dist = G["freqs"], G["grid"], G["fs"], G["strength"], G["dist"][q]
    with h5py.File(G["stack"], "r") as h:
        x = h["ccf"][q].astype(np.float64)
    half = len(x) // 2
    f = np.fft.rfftfreq(2 * half, 1 / fs)
    b0, b1 = np.searchsorted(f, G["band"])
    w = 2 * np.pi * f[b0:b1]
    k0, k1 = wavenumber(grid, c0), wavenumber(grid, c1)
    s = np.interp(f[b0:b1], grid, strength) * (f[b0:b1] >= grid[np.argmax(strength > 0)])
    S = np.zeros(half + 1, np.complex128)
    S[b0:b1] = (j0(k0(w) * dist) + s * j0(k1(w) * dist)) / (1 + s) * band_taper(f, b0, b1)
    pos, neg = branches(x[None], fs, half / fs)
    sym, synthetic = one_sided(pos[0], neg[0], side), np.fft.irfft(S, 2 * half)[: half + 1]
    with np.errstate(all="ignore"):
        m = measure_pair(sym, synthetic[None], dist, fs, freqs, c_ref, u_ref, G["p"], each=True)
        late, period = dist / m["subset_c"][0] - dist * k0(2 * np.pi * freqs) / (2 * np.pi * freqs), 1 / freqs
    return (late + period / 2) % period - period / 2


def own_curves(c, ok, c0, at):
    """Each pair's own values c where ok, at the frequencies `at` of its c0, continued with the shape of c0."""
    ratio = np.full(c0.shape, np.nan)
    ratio[:, at] = np.where(ok, c / c0[:, at], np.nan)
    for q in np.flatnonzero(~ok.any(axis=1)):
        ratio[q] = 1
    return c0 * np.apply_along_axis(without_gaps, 1, ratio)


def correct(m, stack, path, coords, dist, freqs, c_ref, u_ref, p, n_cores, vp_vs=0.0, log=print):
    """Take the bias off the phase velocities m["c"] [pair, frequency] of swant.disp_pairs.measure_all, before the
    spatial quality control -> dict of the levels.  Adds m["mode_delay"] (s; NaN: not corrected).
    c_ref, u_ref: as measure_all takes them; p: the disp settings; vp_vs: of the model."""
    ok = accepted(m["reason"], m["c"])
    rows = np.flatnonzero(ok.any(axis=1))
    log("higher mode: two modes of the model %s along %d paths" % (path, len(rows)))
    with h5py.File(stack, "r") as h:
        shared = dict(stack=stack, dist=dist, fs=float(h.attrs["fs"]), band=(h.attrs["fmin"], h.attrs["fmax"]))
    # the filters of the first and last frequencies reach beyond them: the synthetics fill the band of the correlations
    grid = np.union1d(grid_freqs(*shared["band"]), freqs)
    at = np.searchsorted(grid, freqs)
    c0, c1, has = model_velocities(path, {k: v[rows] for k, v in coords.items()}, grid, n_cores, vp_vs)
    r, f = dist[rows, None], freqs
    ratio = np.where(ok, m["c"], np.nan)[rows] / c0[:, at]
    measured = np.full(len(grid), np.nan)
    enough = np.isfinite(ratio).sum(axis=0) >= MIN_PAIRS
    measured[at[enough]] = np.nanmedian(ratio[:, enough], axis=0)
    c1 = continued(c1, has, grid)
    s0, s1, strength = levels(fj.stack_spectra(stack, rows, grid), c0, c1, has, dist[rows], grid, measured)
    c0, c1, found = c0 * s0, c1 * s1, strength[at] > 0
    shared.update(freqs=freqs, grid=grid, strength=strength, p={**p, "snr_min": 0.0, "max_jackknife_rel": None})
    c_ref, u_ref = (np.broadcast_to(v, m["c"].shape)[rows] for v in (c_ref, u_ref))
    c, own = m["c"][rows], c0
    with processes(n_cores, initializer=_init, initargs=(shared,)) as ex:
        for _ in range(PASSES):
            args = rows, m["side"][rows], c_ref, u_ref, own, c1
            delay = np.where(found, np.array(list(ex.map(_bias, *args, chunksize=20))), 0)
            fixed = r / (r / c - delay)
            known = np.abs(r / fixed - r / c0[:, at]) * f < 0.25
            own = own_curves(fixed, known & ok[rows], c0, at)
    described = np.sum(known & ok[rows], axis=0) >= SHARE * np.sum(ok[rows], axis=0)
    m["mode_delay"] = full = np.full(m["c"].shape, np.nan)
    full[rows] = np.where(known & ok[rows] & found & described, delay, np.nan)
    done = np.isfinite(full)
    before = m["c"][done]
    m["c"][done] = 1 / (1 / m["c"] - full / dist[:, None])[done]
    m["sigma"][done] *= (m["c"][done] / before) ** 2  # of the measurement, not of the delay
    s0, s1, strength = s0[at], s1[at], strength[at]
    band, period = freqs[found], by_period(freqs)
    if band.size:
        k = np.argmax(strength)
        log(
            "higher mode: %s, strongest at %s (%.2f x the fundamental mode)"
            % (told_band(band[0], band[-1], period), told(freqs[k], period), strength[k])
        )
    else:
        log("higher mode: not found in the correlations")
    change = np.abs(100 * m["c"] * m["mode_delay"] / dist[:, None])[done]
    log(
        "higher mode: %d phase velocities corrected%s; %d left as they were: the path differs from the model by a "
        "quarter of a cycle or more"
        % (
            change.size,
            ", median |change| %.2f %%, 95 %% below %.2f %%" % tuple(np.percentile(change, [50, 95]))
            if change.size
            else "",
            (ok & found & ~done).sum(),
        )
    )
    poor = found & ~described
    if poor.any():
        log(
            "WARNING: the model misses the velocities of more than %d %% of the paths by a quarter of a cycle or more at "
            "%d of the %d frequencies with a higher mode, %s: nothing is corrected there. Its structures are too "
            "weak or misplaced: use a model with less smoothing or from more data, or leave disp.higher_mode_model null"
            % (100 * (1 - SHARE), poor.sum(), band.size, told(freqs[poor], period))
        )
    return dict(s0=s0, s1=s1, strength=strength)
