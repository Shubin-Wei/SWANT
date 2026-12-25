"""Phase velocity of the first higher Rayleigh mode of a node model (swant.higher_mode).

The layers, the earth flattening and the secular function are those of the fundamental mode (dsurf_disp96, a port of
Herrmann's surfdisp96): the first change of sign of the secular function above the root of the fundamental mode,
stepping by STEP of its velocity and halving the interval, up to the Vs of the half-space, beyond which no mode exists.
"""

import math

import numpy as np

from .dsurf_disp96 import _dltar4, column_roots, half_space, materials, njit, refine
from .dsurf_sregn import _prepare_flat_model

STEP = 1e-3
F4 = np.float32


@njit(cache=True, nogil=True)
def overtone(n, h, a, b, r, t, c0):
    """The mode above the fundamental one, c0, at the periods t in n layers of thickness h, Vp a, Vs b and density r
    (REAL arrays, the last layer the half-space); NaN where there is none."""
    zd, za, zb, zr = _prepare_flat_model(n, h, a, b, r)[:4]
    d, a, b, r = zd.astype(np.float32), za.astype(np.float32), zb.astype(np.float32), zr.astype(np.float32)
    e, ee, ca = np.empty(5), np.empty(5), np.empty((5, 5))
    out = np.full(t.size, np.nan)
    top = float(b[n - 1])
    for k in range(t.size):
        om = 2 * math.pi / t[k]
        x = c0[k] * (1 + 1e-4)
        fx = _dltar4(om / x, om, d, a, b, r, n, 1, e, ee, ca)
        while x < top:
            y = min(x + STEP * c0[k], top)
            fy = _dltar4(om / y, om, d, a, b, r, n, 1, e, ee, ca)
            if (fx < 0) != (fy < 0):
                for _ in range(30):
                    m = 0.5 * (x + y)
                    if (_dltar4(om / m, om, d, a, b, r, n, 1, e, ee, ca) < 0) == (fx < 0):
                        x = m
                    else:
                        y = m
                out[k] = 0.5 * (x + y)
                break
            x, fx = y, fy
    return out


def two_modes(dep, vs, minthk, t, vp_vs=0.0):
    """Phase velocities [2, period] of the fundamental and the first higher mode at the periods t of the nodes dep, vs.
    Below its cutoff (NaN from the root search) the higher mode takes the Vs of the half-space, the limit it reaches
    at the cutoff -> (velocities, whether the higher mode exists [period])."""
    dep, vs, minthk = np.asarray(dep, F4), np.asarray(vs, F4), F4(minthk)
    c0, flat = column_roots(dep, vs, minthk, t, 0, vp_vs)[:2]
    vp, rho = materials(vs, vp_vs)
    c1 = overtone(*refine(minthk, dep, vp, vs, rho), t, flat)
    has = np.isfinite(c1)
    return np.array([c0, np.where(has, c1, half_space(dep, vs))]), has
