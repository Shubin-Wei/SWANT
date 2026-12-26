"""Bias of the phase velocities by uneven noise sources, estimated from the correlations and taken off (swant disp,
disp.direction_correction; areal arrays), after Yao & van der Hilst (2009, sections 2, 4 and 5; Wang et al. 2016).

Noise of distant sources crosses the array as plane waves.  With E(theta) their energy against the azimuth theta they
come from, the correlation of two stations r apart, the second at azimuth phi from the first, has the spectrum

    C(f) = 1 / (2 pi) int E(theta) exp(i k r cos(theta - phi)) dtheta ,   k = 2 pi f / c.

Even energy gives J0(kr); uneven energy turns the phase of the arrival.  Where E varies slowly the relative change of c is
E'' / (2 E (kr)^2) along the path (Weaver et al. 2009; Froment et al. 2010); on short paths and beside a sharp source
it is not, and the integral is evaluated.

  1. energy: E at every frequency from the correlations of the accepted pairs, both signs of lag, by linear least
     squares with a first-difference smoothing and E >= 0 (energy);
  2. bias: SWANT's own measurement of the correlation that E gives on a path over that of even energy, - 1 (bias);
  3. every measured c is divided by 1 + bias.  Steps 1 to 3 are done PASSES times.

Whitened records have the same power at every station, whatever their gain, distance to the sources and attenuation on
the way, so that the correlations of all pairs share one scale, which the bias does not depend on.
"""

import h5py
import numpy as np
from scipy.linalg import eigh
from scipy.optimize import nnls
from scipy.sparse.linalg import lsmr
from scipy.special import j0

from .correlate import band_taper
from .disp_pairs import one_sided
from .disp_qc import ray_matrix, reject_phase_outliers
from .dispersion import REASONS, accepted, measure_pair, one_run
from .geo import local_xy_km, nearest_neighbour_km
from .resources import limit_threads, processes
from .signal import branches

AZIMUTHS = np.arange(0.0, 360.0, 4.0)  # of E, linear in between (Yao & van der Hilst 2009)
PASSES = 2  # their simulations settle after one or two
CHUNK = 1000  # pairs in memory at a time


def plane_waves(kr, phi):
    """Correlation spectra [n, azimuth] of unit energy at each of AZIMUTHS (E linear in between), for the phases kr [n]
    and the path azimuths phi (degrees, scalar or [n]).  The integral over theta is a sum over equal steps, exact below
    half their number of oscillations: more steps than the largest kr and the harmonics of E."""
    n = len(AZIMUTHS)
    fine = int(np.ceil((np.max(kr) + 2 * n) / n))
    out = np.zeros((len(kr), n), np.complex128)
    for j in range(fine):
        at = np.radians(AZIMUTHS + 360.0 / n * j / fine - np.reshape(phi, (-1, 1)))
        wave = np.exp(1j * np.asarray(kr)[:, None] * np.cos(at)) / (n * fine)
        out += (1 - j / fine) * wave + j / fine * np.roll(wave, 1, axis=1)
    return out


def energy(C, kr, phi):
    """E at AZIMUTHS, mean 1, from the correlation spectra C [n] at one frequency of pairs of phase kr and azimuth phi
    (Yao & van der Hilst 2009, eq. 17).  Weight of the smoothing: generalised cross-validation (Golub et al. 1979)."""
    n = len(AZIMUTHS)
    A, b, yy = np.zeros((n, n)), np.zeros(n), np.sum(np.abs(C) ** 2)
    for k in range(0, len(C), CHUNK):
        s = slice(k, k + CHUNK)
        G = plane_waves(kr[s], phi[s])
        A += (G.conj().T @ G).real
        b += (G.conj().T @ C[s]).real
    D = np.roll(np.eye(n), 1, axis=1) - np.eye(n)
    # A v = g (A + D'D) v: for every weight w the solution, its misfit and its degrees of freedom are sums over v
    scale = np.trace(A) / n
    g, V = eigh(A, A + scale * D.T @ D)
    h = V.T @ b
    best = np.inf
    for w in np.logspace(-6, 6, 121):
        q = 1.0 / (g + w * (1 - g))
        rss = yy - 2 * np.sum(q * h**2) + np.sum(g * (q * h) ** 2)
        gcv = rss / (2 * len(C) - np.sum(g * q)) ** 2
        if gcv < best:
            best, weight = gcv, w * scale
    L = np.linalg.cholesky(A + weight * D.T @ D)
    E = nnls(L.T, np.linalg.solve(L, b))[0]
    return E / E.mean()


def map_velocities(c, dist, start, end, spacing):
    """Phase velocities along the paths through the smooth map (straight rays, nodes `spacing` km apart) of all their
    measured values c.  With each path's own c the bias would be explained by energy along the path."""
    A, ref = ray_matrix(start, end, dist, spacing), np.median(c)
    return dist / (dist / ref + A @ lsmr(A, dist / c - dist / ref, atol=1e-8, btol=1e-8)[0])


G = {}


def _init(shared):
    G.update(shared)
    limit_threads(1)


def bias(dist, phi, side, c_ratio, c_ref, u_ref):
    """Relative change of the measured c by the energy G["E"] [frequency, azimuth] on one path, at the frequencies; NaN
    where the correlation of E or of even energy gives no value, or where their phases differ by a quarter of a cycle
    or more: the direct wave then no longer leads the arrival.  The path has c_ratio x the reference velocities, the
    phase and with it the group velocity: u = c / (1 - d ln c / d ln f).  Both correlations are measured at one more frequency at each end and over a quarter octave more than the band of the correlations: the
    last frequencies of a measurement need arrivals beyond them."""
    E, freqs, fs, nlag = G["E"], G["freqs"], G["fs"], G["nlag"]
    more = np.r_[freqs[0] ** 2 / freqs[1], freqs, freqs[-1] ** 2 / freqs[-2]]
    c_more, u_more = (c_ratio * np.pad(v, 1, "edge") for v in (c_ref, u_ref))
    half = nlag // 2
    f = np.fft.rfftfreq(2 * half, 1 / fs)
    b0, b1 = np.searchsorted(f, [G["band"][0] / 2**0.25, G["band"][1] * 2**0.25])
    kr = 2 * np.pi * f[b0:b1] * dist / np.interp(f[b0:b1], more, c_more)
    at = np.interp(np.log(f[b0:b1]), np.log(freqs), np.arange(len(freqs)))
    lo = np.minimum(at.astype(int), len(freqs) - 2)
    Ef = E[lo] + (at - lo)[:, None] * (E[lo + 1] - E[lo])
    c = []
    for wave in (np.sum(plane_waves(kr, phi) * Ef, axis=1), j0(kr)):
        S = np.zeros(f.size, np.complex128)
        S[b0:b1] = wave * band_taper(f, b0, b1)
        x = np.fft.irfft(S, 2 * half)
        pos, neg = branches(np.r_[x[-half:], x[: half + 1]][None], fs, half / fs)
        sym = one_sided(pos[0], neg[0], side)
        c.append(measure_pair(sym, np.empty((0, half + 1)), dist, fs, more, c_more, u_more, G["p"])["c"][1:-1])
    cycles = dist * freqs * np.abs(1 / c[0] - 1 / c[1])
    return np.where(cycles < 0.25, c[0] / c[1] - 1, np.nan)


def without_gaps(v):
    """A reference curve with its undefined ends and gaps (no value is accepted there) filled from the nearest values."""
    k = np.flatnonzero(np.isfinite(v))
    return np.interp(np.arange(len(v)), k, v[k])


def spectra(h, rows, freqs):
    """Spectra [row, frequency] of the correlations `rows` of an open stack.h5."""
    lag = (np.arange(h["ccf"].shape[1]) - h["ccf"].shape[1] // 2) / float(h.attrs["fs"])
    wave = np.exp(-2j * np.pi * np.outer(lag, freqs))
    return np.concatenate([h["ccf"][rows[k : k + CHUNK]] @ wave for k in range(0, len(rows), CHUNK)])


def correct(m, stack, coords, dist, freqs, c_ref, u_ref, p, n_cores, log=print):
    """Take the bias off the phase velocities m["c"] [pair, frequency] of swant.disp_pairs.measure_all, before the
    spatial quality control -> E [frequency, azimuth].  Adds m["direction_bias"]; accepted values whose bias has no
    value are rejected (source_direction).  c_ref, u_ref: as measure_all takes them; p: the disp settings."""
    c0, R = m["c"].copy(), REASONS["source_direction"]
    start, end = np.split(
        np.c_[local_xy_km(np.r_[coords["lon1"], coords["lon2"]], np.r_[coords["lat1"], coords["lat2"]])], 2
    )
    sites = np.unique(np.r_[np.c_[coords["lon1"], coords["lat1"]], np.c_[coords["lon2"], coords["lat2"]]], axis=0)
    spacing = np.median(nearest_neighbour_km(*sites.T))
    rows = np.flatnonzero(accepted(m["reason"], c0).any(axis=1))
    with h5py.File(stack, "r") as h:
        X, phi = spectra(h, rows, freqs), h["az_deg"][:]
        shared = dict(
            freqs=freqs, fs=float(h.attrs["fs"]), nlag=h["ccf"].shape[1], band=(h.attrs["fmin"], h.attrs["fmax"])
        )
    # noise-free correlations: no signal-to-noise ratio; one wavelength, so that the cycle count starts below the band
    shared["p"] = {**p, "snr_min": 0.0, "min_wavelengths": 1.0, "max_jackknife_rel": None}
    c_ref, u_ref = (np.apply_along_axis(without_gaps, 1, np.broadcast_to(v, c0.shape)[rows]) for v in (c_ref, u_ref))
    ratio = np.nanmedian(np.where(accepted(m["reason"], c0), c0, np.nan)[rows] / c_ref, axis=1)
    b = np.zeros(c0.shape)
    for n in range(PASSES):
        good = {"c": c0 / (1 + b), "reason": m["reason"].copy(), "snr": m["snr"]}
        reject_phase_outliers(good, coords, dist, freqs, p["min_points"])
        ok = accepted(good["reason"], good["c"])[rows]
        E = np.full((len(freqs), len(AZIMUTHS)), np.nan)
        for k in np.flatnonzero(ok.sum(axis=0) >= len(AZIMUTHS)):
            q = rows[ok[:, k]]
            c = good["c"][q, k]
            c = map_velocities(c, dist[q], start[q], end[q], max(spacing, np.median(c) / freqs[k]))
            E[k] = energy(X[ok[:, k], k], 2 * np.pi * freqs[k] * dist[q] / c, phi[q])
        has = np.isfinite(E[:, 0])
        if not has.any():
            raise RuntimeError(
                "disp.direction_correction: no frequency has the %d accepted pairs the noise energy needs; set it to "
                "false" % len(AZIMUTHS)
            )
        E = np.array([np.interp(np.log(freqs), np.log(freqs[has]), e[has]) for e in E.T]).T
        with processes(n_cores, initializer=_init, initargs=({**shared, "E": E},)) as ex:
            args = dist[rows], phi[rows], m["side"][rows], ratio, c_ref, u_ref
            b[rows] = list(ex.map(bias, *args, chunksize=20))
        log(
            "  source direction, pass %d of %d: noise energy at %d of %d frequencies"
            % (n + 1, PASSES, has.sum(), len(freqs))
        )
    ok = accepted(m["reason"], c0)
    m["reason"][ok & ~np.isfinite(b)] |= R
    factor = np.where(np.isfinite(b), 1 + b, 1.0)
    m["c"], m["sigma"] = c0 / factor, m["sigma"] / factor  # sigma: of the measurement, not of the bias
    m["direction_bias"] = np.where(ok, b, np.nan)
    for q in np.flatnonzero((m["reason"] & R).any(axis=1)):
        one_run(accepted(m["reason"][q], m["c"][q]), m["snr"][q], p["min_points"], m["reason"][q])
    done = np.abs(100 * m["direction_bias"][ok & np.isfinite(b)])
    log(
        "source direction: %d phase velocities corrected, median |change| %.2f %%, 95 %% below %.2f %%; %d rejected "
        "because the source direction leaves their bias undetermined"
        % (done.size, *np.percentile(done, [50, 95]), (ok & ~np.isfinite(b)).sum())
    )
    return E
