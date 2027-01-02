"""The 3-D Vs model of the synthetic examples (swant example) and the travel times of Rayleigh waves through it.

A half-graben with a granite in its footwall, in an area of about 14 x 14 km and 3 km deep.  x is east, y north, z depth
(km).  The velocities are measured ones:
  rock     around the structures: the generic rock profile of Boore and Joyner (1997, doi:10.1785/BSSA0870020327)
  basin    sediments of 0.5 km/s at the surface and 1.0 km/s more per km, as in the boreholes of the Kanto basin
           (about 2 km/s at 1.5 km; Yoshimoto and Takemura 2014, doi:10.1186/1880-5981-66-100)
  granite  2.80 km/s at 0.775 km and 3.25 km/s at 2.15 km, the log of the SAFOD pilot hole (Boness and Zoback 2004,
           doi:10.1029/2003GL019020)
  fault    a damage zone 1.5 km wide, 45 % slower in its middle at the surface and not slower below 3 km, as the
           Calico fault (40-50 %; Cochran et al. 2009, doi:10.1130/G25460A.1; 3 km: Yang et al. 2011,
           doi:10.1111/j.1365-246X.2011.05055.x)
"""

import numpy as np
from numba import njit, prange

from .inversion.dsurf_disp96 import brocher, surfdisp96

STRIKE, DIP = np.radians(20.0), np.radians(65.0)  # of the fault, which dips to the east-south-east
TRACE = 0.8  # km east of the centre, where the fault crosses y = 0
BASIN_DEPTH, BASIN_WIDTH, BASIN_HALF_LENGTH = 0.6, 5.5, 5.5  # km, deepest at the fault
GRANITE_CENTRE, GRANITE_AXES, GRANITE_TOP = (-3.4, 0.6), (2.2, 3.0), 0.3  # km, across and along the fault
DAMAGE, DAMAGE_WIDTH, DAMAGE_DEPTH = 0.45, 1.5, 3.0


def rock(z):
    """Vs (km/s) of generic rock."""
    z = np.maximum(z, 0.001)
    parts = [2.206 * z**0.272, 3.542 * z**0.407, 2.505 * z**0.199, 2.927 * z**0.086]
    return np.select([z <= 0.03, z <= 0.19, z <= 4.0, z <= 8.0], parts, 2.927 * 8**0.086)


def _edge(d, width):
    """1 inside (d < 0), 0 outside, a cosine of that width in between."""
    return 0.5 * (1 - np.sin(np.pi * np.clip(d / width, -0.5, 0.5)))


def across_along(x, y):
    """Distances (km) from the trace of the fault, to the east-south-east, and along it, to the north-north-east."""
    e, c, s = x - TRACE, np.cos(STRIKE), np.sin(STRIKE)
    return e * c - y * s, e * s + y * c


def vs(x, y, z):
    """Vs (km/s) of the model."""
    p, q = across_along(x, y)
    from_fault = p - z / np.tan(DIP)
    base = BASIN_DEPTH * np.clip(1 - p / BASIN_WIDTH, 0, 1) * np.sqrt(np.clip(1 - (q / BASIN_HALF_LENGTH) ** 2, 0, 1))
    basin = (base > 0.01) * _edge(z - base, 0.05) * _edge(-from_fault, 0.4)
    ring = np.hypot((p - GRANITE_CENTRE[0]) / GRANITE_AXES[0], (q - GRANITE_CENTRE[1]) / GRANITE_AXES[1])
    granite = _edge((ring - 1) * min(GRANITE_AXES), 0.4) * _edge(GRANITE_TOP - z, 0.2)
    damage = DAMAGE * np.clip(1 - z / DAMAGE_DEPTH, 0, 1)
    damage = damage * np.cos(np.pi * np.clip(from_fault * np.sin(DIP) / DAMAGE_WIDTH, -0.5, 0.5)) ** 2
    around = rock(z)
    hard = (around + granite * np.maximum(np.minimum(2.55 + 0.327 * z, 3.5) - around, 0)) * (1 - damage)
    return hard + basin * (0.5 + 1.0 * z - hard)


TOPS = np.r_[np.arange(0, 1, 0.05), np.arange(1, 3, 0.1), np.arange(3, 8.1, 0.5)]  # km, of the layers of a column
THICKNESS = np.r_[np.diff(TOPS), 0]


def column_velocity(v, freqs, group=False):
    """Phase (or group) velocities (km/s) of the fundamental Rayleigh wave at the frequencies (Hz, increasing) in a column
    with Vs v in the layers TOPS."""
    vp, rho = brocher(v)
    out = np.zeros(60)
    layers = (np.asarray(q, np.float32) for q in (THICKNESS, vp, v, rho))
    surfdisp96(*layers, len(v), 1 / freqs[::-1], out, int(group))
    return out[: len(freqs)][::-1]


def _velocity(args):
    return column_velocity(*args)


def phase_velocity_maps(x, freqs, each=map):
    """Phase velocities [freq, x, y] (km/s) of the model on the nodes x (km, the same in x and y); each: the map function
    that does the columns."""
    east, north = np.meshgrid(x, x, indexing="ij")
    v = vs(east[..., None], north[..., None], TOPS + THICKNESS / 2).reshape(-1, len(TOPS))
    different, which = np.unique(v, axis=0, return_inverse=True)
    c = each(_velocity, [(column, freqs) for column in different])
    return np.array(list(c))[which.ravel()].T.reshape(len(freqs), len(x), len(x))


@njit(cache=True)
def _sweep(s, h, x0, y0, s0, tol=1e-5):
    """Fast sweeping (Zhao 2005) of |grad(s0 r + t)| = s from the point (x0, y0), in grid units -> t."""
    n, m = s.shape
    t = np.full((n, m), np.inf)
    for i in range(max(0, int(x0) - 2), min(n, int(x0) + 4)):
        for j in range(max(0, int(y0) - 2), min(m, int(y0) + 4)):
            r = np.hypot(i - x0, j - y0)
            if r < 1.5:
                t[i, j] = 0.5 * (s[i, j] - s0) * r * h
    near = np.isfinite(t)
    for _ in range(20):
        change = 0.0
        for turn in range(4):
            for a in range(n):
                i = a if turn & 1 else n - 1 - a
                for b in range(m):
                    j = b if turn & 2 else m - 1 - b
                    if near[i, j]:
                        continue
                    dx, dy = i - x0, j - y0
                    r = np.hypot(dx, dy)
                    best = t[i, j]
                    for k in (-1, 1):  # from the neighbours on one side in x, on one in y, and from one of both
                        tx = t[i - k, j] if 0 <= i - k < n else np.inf
                        ty = t[i, j - k] if 0 <= j - k < m else np.inf
                        best = min(best, tx + h * (s[i, j] - s0 * (r - np.hypot(dx - k, dy))),
                                   ty + h * (s[i, j] - s0 * (r - np.hypot(dx, dy - k))))  # fmt: skip
                        for q in (-1, 1):
                            other = t[i, j - q] if 0 <= j - q < m else np.inf
                            if not (np.isfinite(tx) and np.isfinite(other)):
                                continue
                            gx, gy = k * s0 * dx / r - tx / h, q * s0 * dy / r - other / h
                            under = (gx + gy) ** 2 - 2 * (gx * gx + gy * gy - s[i, j] ** 2)
                            if under >= 0:
                                u = 0.5 * (np.sqrt(under) - gx - gy)
                                if u + gx >= 0 and u + gy >= 0:
                                    best = min(best, u * h)
                    if best < t[i, j]:
                        change = max(change, t[i, j] - best if np.isfinite(t[i, j]) else 1.0)
                        t[i, j] = best
        if change < tol:
            break
    return t


@njit(cache=True)
def _weights(p, x):
    u = (p - x[0]) / (x[1] - x[0])
    i = min(max(int(u), 0), len(x) - 2)
    return i, u - i


@njit(cache=True, parallel=True)
def travel_times(stations, points, x, c):
    """Phase times (s) [point, station, freq] of the fastest path from points [n, 2] to stations [k, 2] (km) through the
    maps c [freq, x, y]."""
    out = np.empty((len(points), len(stations), len(c)))
    h = x[1] - x[0]
    for job in prange(len(stations) * len(c)):
        k, f = job // len(c), job % len(c)
        s = 1 / c[f]
        (i, u), (j, v) = _weights(stations[k, 0], x), _weights(stations[k, 1], x)
        at = lambda g, i, j, u, v: (  # noqa: E731
            (1 - u) * ((1 - v) * g[i, j] + v * g[i, j + 1]) + u * ((1 - v) * g[i + 1, j] + v * g[i + 1, j + 1])
        )
        s0 = at(s, i, j, u, v)
        t = _sweep(s, h, i + u, j + v, s0)
        for q in range(len(points)):
            (i, u), (j, v) = _weights(points[q, 0], x), _weights(points[q, 1], x)
            r = np.hypot(points[q, 0] - stations[k, 0], points[q, 1] - stations[k, 1])
            out[q, k, f] = s0 * r + at(t, i, j, u, v)
    return out
