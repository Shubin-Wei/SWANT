"""Analytical Love-wave phase-velocity partials of a layered model (slegn96 / Rodi 1975) in Numba.

Follows slegn96 of Computer Programs in Seismology (Herrmann 2013), subroutines shfunc and energy, as written out in
real arithmetic by nqdu/JDSurfG (slegn96.cpp): the displacement u and stress of the SH eigenfunction are propagated
from the half-space to the surface, and the energy integrals I0 = sum rho int u^2, I1 = sum mu int u^2 give

    dc/dVs  = c rho Vs int(u^2 + u'^2 / k^2) / I1
    dc/drho = c / 2 int((Vs^2 - c^2) u^2 + Vs^2 u'^2 / k^2) / I1

of each layer (Takeuchi & Saito 1972; Aki & Richards 2002, sect. 7.3).  Love waves do not depend on Vp.  The u^2 term
of dc/dVs belongs to Vsh and the u'^2 term to Vsv; it is returned apart (dcdh) for radial anisotropy.
"""

import math

import numpy as np
from numba import njit

F8 = np.float64

_TWOPI = 2.0 * F8(np.float32(3.1415926535898))  # as slegn96
_SMALL = 1.0e-10  # smallest vertical wavenumber, slegn96 energy


@njit(cache=True, nogil=True)
def _propagate(n, zd, mu, nu, oscillating, u, s):
    """Displacement u and stress s = mu du/dz at the top of every layer, s(surface) = 0, u(surface) = 1."""
    growth = np.zeros(n, F8)  # ln of the factor taken out of layer m
    u[n - 1], s[n - 1] = 1.0, -mu[n - 1] * nu[n - 1]
    for m in range(n - 2, -1, -1):
        q = nu[m] * zd[m]
        if oscillating[m]:
            cosq, y, z, taken = math.cos(q), math.sin(q) / nu[m], -nu[m] * math.sin(q), 0.0
        else:
            fac = math.exp(-2.0 * q) if q < 18.0 else 0.0
            cosq, sinq, taken = 0.5 * (1.0 + fac), 0.5 * (1.0 - fac), q
            y, z = sinq / nu[m], nu[m] * sinq
        um = cosq * u[m + 1] - y / mu[m] * s[m + 1]
        sm = -z * mu[m] * u[m + 1] + cosq * s[m + 1]
        largest = max(abs(um), abs(sm))
        u[m], s[m] = um / largest, sm / largest
        growth[m] = taken + math.log(largest)
    total, top = 0.0, u[0]
    s[0] = 0.0
    u[0] = 1.0
    for m in range(1, n):
        total += growth[m - 1]
        fact = math.exp(-total) / top if total < 80.0 else 0.0
        u[m] *= fact
        s[m] *= fact


@njit(cache=True, nogil=True)
def _layer_integrals(h, k, mu, nu, oscillating, u0, s0, u1, s1):
    """int u^2 dz and int (du/dz)^2 dz over a layer of thickness h from u and s at its top (0) and bottom (1)."""
    hw, y, q = 0.5 / k, 0.5 / (k * mu * nu), nu * h
    if oscillating:  # imaginary vertical wavenumber: exponential amplitudes a1 - i b1 and a0 + i b0
        sn, cs = math.sin(q), math.cos(q)
        a1, b1, a0, b0 = hw * u1, y * s1, hw * u0, y * s0
        real = (a1 * a1 - b1 * b1) + (a0 * a0 - b0 * b0)
        imag = 2.0 * (a0 * b0 - a1 * b1)
        same = k * k * (sn * cs * real + sn * sn * imag) / nu
        hr, hi = cs * a1 - sn * b1, -sn * a1 - cs * b1
        cross = 2.0 * k * k * h * (hr * a0 - hi * b0)
        return same + cross, -nu * nu * (same - cross)
    up, down = hw * u1 + y * s1, hw * u0 - y * s0
    decay = math.exp(-q)
    same = 0.5 * (1.0 - decay * decay) / nu * k * k * (up * up + down * down)
    cross = 2.0 * k * k * h * decay * up * down
    return same + cross, nu * nu * (same - cross)


@njit(cache=True, nogil=True)
def slegn96_flat(n, zd, zb, zrho, vtp, rtp, t, c, dcdb, dcdr, dcdh):
    """dc/dVs, dc/drho and dc/dVsh (the u^2 term of dc/dVs) of the flattened layers (thickness zd, the last a
    half-space; Vs zb, density zrho) at period t and flat-earth phase velocity c, with respect to the spherical ones
    (vtp, rtp: flattened / spherical)."""
    omega = _TWOPI / t
    k = omega / c
    mu, nu = np.empty(n, F8), np.empty(n, F8)
    oscillating = np.empty(n, np.bool_)
    for m in range(n):
        xkb = omega / zb[m]
        mu[m] = zrho[m] * zb[m] * zb[m]
        nu[m] = max(_SMALL, math.sqrt((k + xkb) * abs(k - xkb)))
        oscillating[m] = k < xkb
    u, s = np.empty(n, F8), np.empty(n, F8)
    _propagate(n, zd, mu, nu, oscillating, u, s)
    energy = 0.0
    for m in range(n):
        if m < n - 1:
            uu, dudu = _layer_integrals(zd[m], k, mu[m], nu[m], oscillating[m], u[m], s[m], u[m + 1], s[m + 1])
        else:
            uu, dudu = 0.5 / nu[m] * u[m] * u[m], 0.5 * nu[m] * u[m] * u[m]
        energy += mu[m] * uu
        dudu /= k * k
        dcdb[m] = c * zrho[m] * zb[m] * (uu + dudu) * vtp[m]
        dcdh[m] = c * zrho[m] * zb[m] * uu * vtp[m]
        dcdr[m] = 0.5 * c * (zb[m] * zb[m] * (uu + dudu) - c * c * uu) * rtp[m]
    for m in range(n):
        dcdb[m] /= energy
        dcdr[m] /= energy
        dcdh[m] /= energy
