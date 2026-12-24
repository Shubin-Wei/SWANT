"""Travel times over topography, for the fast marching and the rays of DSurfTomo's propagation grid.

A path on the map with the unit direction e is longer on the ground by sqrt(1 + e.m.e), with m = grad h grad h^T of the
elevation h smoothed for the period (swant.topography).  The travel time then follows the eikonal equation with
elliptical anisotropy p.(I + m)^-1.p = 1 / v^2, p = grad T on the map (Hao et al. 2024; SurfATT).  It is the isotropic
equation |p| = 1 / w with w = v sqrt(n.(I + m)^-1.n), n the direction of p; so the march of dsurf_fmm runs in the map w:
first with n of the straight paths from the source, then with n of the times so found.  The rays follow
(I + m)^-1 p, not p, and their steps have the length on the ground.

m: arrays [3, nnz + 1, nnx + 1] at the nodes, components xx, xz, zz (x: colatitude, z: longitude, both in km / km;
1-based as the velocities).
"""

import math

from numba import njit


@njit(cache=True)
def at(F, m, x, z, gox, goz, dnx, dnz):
    """The components of m at (x, z), bilinear, constant beyond the edges."""
    nnz, nnx = m.shape[1] - 1, m.shape[2] - 1
    a = min(max((x - gox) / dnx, F(0.0)), F(nnx - 1))
    b = min(max((z - goz) / dnz, F(0.0)), F(nnz - 1))
    i, j = min(int(a), nnx - 2), min(int(b), nnz - 2)
    a, b = a - F(i), b - F(j)
    i, j = i + 1, j + 1
    w00, w01 = (F(1.0) - a) * (F(1.0) - b), a * (F(1.0) - b)
    w10, w11 = (F(1.0) - a) * b, a * b
    return (
        w00 * m[0, j, i] + w01 * m[0, j, i + 1] + w10 * m[0, j + 1, i] + w11 * m[0, j + 1, i + 1],
        w00 * m[1, j, i] + w01 * m[1, j, i + 1] + w10 * m[1, j + 1, i] + w11 * m[1, j + 1, i + 1],
        w00 * m[2, j, i] + w01 * m[2, j, i + 1] + w10 * m[2, j + 1, i] + w11 * m[2, j + 1, i + 1],
    )


@njit(cache=True)
def raised(xx, xz, zz, px, pz):
    """(I + m)^-1 p: the direction of the ray whose times have the gradient p."""
    det = (1 + xx) * (1 + zz) - xz * xz
    return ((1 + zz) * px - xz * pz) / det, ((1 + xx) * pz - xz * px) / det


@njit(cache=True)
def stretch(xx, xz, zz, ex, ez):
    """Length on the ground over the length on the map in the direction e (any length)."""
    return math.sqrt(1 + (xx * ex * ex + 2 * xz * ex * ez + zz * ez * ez) / (ex * ex + ez * ez))


@njit(cache=True)
def _slowness_ratio(xx, xz, zz, px, pz):
    qx, qz = raised(xx, xz, zz, px, pz)
    return math.sqrt((px * qx + pz * qz) / (px * px + pz * pz))


@njit(cache=True)
def slow_from_source(F, v, m, scx, scz, gox, goz, dnx, dnz, mgox, mgoz, mdnx, mdnz):
    """The map v on a grid of its own (origin gox, goz, steps dnx, dnz) -> w for the straight paths from the source;
    m on the grid mgox, mgoz, mdnx, mdnz."""
    out = v.copy()
    for i in range(1, v.shape[1]):
        x = gox + F(i - 1) * dnx
        ex = x - scx
        for j in range(1, v.shape[0]):
            z = goz + F(j - 1) * dnz
            ez = (z - scz) * math.sin(x)
            if ex == 0 and ez == 0:
                continue
            xx, xz, zz = at(F, m, x, z, mgox, mgoz, mdnx, mdnz)
            px, pz = (1 + xx) * ex + xz * ez, xz * ex + (1 + zz) * ez
            out[j, i] = v[j, i] * _slowness_ratio(xx, xz, zz, px, pz)
    return out


@njit(cache=True)
def slow_from_times(F, v, w, m, ttn, scx, scz, gox, goz, dnx, dnz, keep):
    """w again, with the direction of the gradient of the times ttn at the nodes that have been marched and are
    more than `keep` nodes from the source (closer, the straight path is the better direction)."""
    out = w.copy()
    isx, isz = int((scx - gox) / dnx) + 1, int((scz - goz) / dnz) + 1
    for i in range(2, v.shape[1] - 1):
        s = math.sin(gox + F(i - 1) * dnx)
        for j in range(2, v.shape[0] - 1):
            if abs(i - isx) <= keep and abs(j - isz) <= keep:
                continue
            if min(ttn[j, i - 1], ttn[j, i + 1], ttn[j - 1, i], ttn[j + 1, i]) <= 0:
                continue
            px = (ttn[j, i + 1] - ttn[j, i - 1]) / dnx
            pz = (ttn[j + 1, i] - ttn[j - 1, i]) / (dnz * s)
            if px == 0 and pz == 0:
                continue
            out[j, i] = v[j, i] * _slowness_ratio(m[0, j, i], m[1, j, i], m[2, j, i], px, pz)
    return out
