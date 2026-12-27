"""Which phase convention correlations read from files follow: the constant phase of their surface waves, measured.

The correlation C of noise has at positive lags the far-field phase -(k r - pi/4) (Yao et al. 2006; close to it for the
Rayleigh and Love waves of station triples, Lin et al. 2008, section 4.2).  Files also hold -C, dC/dt or the empirical
Green's function -dC/dt (Yao et al. 2006), whose phase is turned by 180, 90 or -90 degrees: read as C, every travel time
is off by half or a quarter of a period.

Pairs at many distances separate such a constant phase from the velocity.  With phi_j the phase of pair j at one
frequency and H the exact outgoing wave of the correlation (ftan.hankel_correct), the sum over the pairs
S(c) = sum exp(i phi_j) conj(H(k r_j)) / |H| is largest in modulus at the phase velocity, whatever phase the pairs have
in common (the phase-shift method, Park et al. 1998), and the phase of S there is that common phase: 0 for C.
  pairs         2-7 wavelengths long (disp.min_wavelengths; the farthest offsets of Park 2011)
  a frequency   counts when S is beyond chance: Rayleigh test of the n phases, exp(-n R^2) < 0.01 / (velocities tried),
                R = |S| / n
  its weight    1 / error^2: velocity and common phase are the slope and the intercept of a straight line through the
                phases against distance x, so the phase has the error sigma sqrt((1 + (mean x / sd x)^2) / n), with
                sigma^2 = -2 ln R the scatter of the phases: large where the pairs reach few wavelengths.
                An error of 0.1 rad, small against the 22.5 degrees below, is added to that of every frequency:
                otherwise clean correlations rest on the one or two best frequencies
  the verdict   the weighted circular mean over the frequencies: the data name a convention when their phases are not
                random (Rayleigh test, p < 0.01) and the mean is within 22.5 degrees of it, half way to the border
                between two conventions; otherwise they do not decide
"""

import numpy as np
from scipy.special import h2vp, hankel2

from .config import CONVENTIONS

WAVELENGTHS = (2.0, 7.0)
MIN_PAIRS = 20
MAX_PAIRS = 2000  # of a frequency, evenly over the distances
TOLERANCE = 22.5  # degrees
FLOOR = 0.1  # rad
CHANCE = 0.01  # probability of random phases passing the Rayleigh test, exp(-n R^2)


def _outgoing(kr, love):
    """exp(-i phase) of the correlation's outgoing wave at kr, from a table of its distance from the far field."""
    x = np.geomspace(1.0, 1e3, 2000)
    exact = h2vp(1, x) if love else hankel2(0, x)
    beyond = np.angle(exact * np.exp(1j * (x - np.pi / 4)))
    return np.exp(-1j * (kr - np.pi / 4 - np.interp(kr, x, beyond)))


def _spectra(y, dist, fs, f, vrange):
    """The spectrum at f of the surface waves in the one-sided correlations y [n, nt] of pairs dist [n] km apart."""
    v0, v1 = (float(v) for v in vrange)
    t = np.arange(y.shape[1]) / fs
    # from one period before the fastest arrival to one after the slowest (group velocity: 0.6 v_slow, swant.init)
    rise = (t - dist[:, None] / v1) * f + 1
    fall = (dist[:, None] / (0.6 * v0) - t) * f + 1
    window = 0.5 - 0.5 * np.cos(np.pi * np.clip(np.minimum(rise, fall), 0, 1))
    return (y * window) @ np.exp(-2j * np.pi * f * t)


def parity(pos, neg, dist, fs, freqs, vrange):
    """Whether the waves of the two lag branches have the same sign (1: even in the lag, as C), opposite ones (-1: odd, as
    its derivative), or the data do not show it (0).  For each pair the mean over the frequencies of cos(phase of one
    branch - phase of the other), which does not depend on their amplitudes; its mean over the pairs counts beyond 3
    standard errors."""
    cos = np.full((len(freqs), dist.size), np.nan)
    for q, f in enumerate(freqs):
        use = np.flatnonzero((dist >= WAVELENGTHS[0] * vrange[0] / f) & (dist <= WAVELENGTHS[1] * vrange[1] / f))
        p, n = (_spectra(y[use], dist[use], fs, f, vrange) for y in (pos, neg))
        cos[q, use] = (p * n.conj()).real / (np.abs(p * n) + 1e-300)
    some = np.isfinite(cos).any(axis=0)
    if some.sum() < MIN_PAIRS:
        return 0
    m = np.nanmean(cos[:, some], axis=0)
    return int(np.sign(m.mean())) if abs(m.mean()) > 3 * m.std() / np.sqrt(m.size) else 0


def common_phase(y, dist, fs, freqs, vrange, love=False):
    """One-sided correlations y [n, nt] of pairs dist [n] km apart -> (phase in degrees left after the wave of C,
    its weight, phase velocity), each [nf]; NaN where fewer than MIN_PAIRS pairs are 2-7 wavelengths long or the
    velocity is at the edge of the range vrange."""
    v0, v1 = (float(v) for v in vrange)
    c = np.exp(np.arange(np.log(v0), np.log(v1), 0.0025))
    out = np.full((3, len(freqs)), np.nan)
    for q, f in enumerate(freqs):
        use = np.flatnonzero((dist >= WAVELENGTHS[0] * v0 / f) & (dist <= WAVELENGTHS[1] * v1 / f))
        if use.size < MIN_PAIRS:
            continue
        use = use[np.argsort(dist[use])]
        use = use[np.unique(np.linspace(0, use.size - 1, min(use.size, MAX_PAIRS)).astype(int))]
        d = dist[use]
        X = _spectra(y[use], d, fs, f, vrange)
        kr = 2 * np.pi * f * d / c[:, None]
        inside = (kr >= 2 * np.pi * WAVELENGTHS[0]) & (kr <= 2 * np.pi * WAVELENGTHS[1])
        n = inside.sum(axis=1)
        wave = np.conj(_outgoing(kr, love)) * (X / (np.abs(X) + 1e-300))
        score = np.where(n >= MIN_PAIRS, np.abs(np.sum(wave * inside, axis=1)) ** 2 / np.maximum(n, 1), 0.0)
        k = int(np.argmax(score))
        if score[k] == 0:
            continue
        for _ in range(3):  # the same pairs for every velocity near it: their number grows with the wavelength
            S = np.where(np.abs(c / c[k] - 1) < 0.1, wave[:, inside[k]].sum(axis=1), 0)
            used, k = inside[k], int(np.argmax(np.abs(S)))
        if used.sum() < MIN_PAIRS:
            continue
        x, coherence = kr[k, used], np.abs(S[k]) / used.sum()
        if 0 < k < c.size - 1 and x.size * coherence**2 > np.log(c.size / CHANCE):
            variance = -2 * np.log(coherence) * (1 + (x.mean() / x.std()) ** 2) / x.size
            weight = 1 / (variance + FLOOR**2)
            out[:, q] = np.degrees(np.angle(S[k])), weight, c[k]
    return tuple(out)


def combine(phase, weight):
    """-> (mean phase in degrees, convention the data show relative to C or None when they do not decide)."""
    ok = np.isfinite(phase)
    if not ok.any():
        return np.nan, None
    w = weight[ok]
    mean = np.sum(w * np.exp(1j * np.radians(phase[ok]))) / w.sum()
    angle = float(np.degrees(np.angle(mean)))
    off = {name: abs((angle - turn + 180) % 360 - 180) for name, turn in CONVENTIONS.items()}
    name = min(off, key=off.get)
    certain = w.sum() ** 2 / np.sum(w**2) * np.abs(mean) ** 2 > -np.log(CHANCE)
    return angle, name if certain and off[name] <= TOLERANCE else None


def shown(stated, relative):
    """The convention of data stated to be `stated` that, turned to C accordingly, look like `relative`."""
    turn = (CONVENTIONS[stated] + CONVENTIONS[relative] + 180) % 360 - 180
    return next(name for name, v in CONVENTIONS.items() if (v - turn) % 360 == 0)
