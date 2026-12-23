"""Beam power of the noise field from the stacked cross-correlations (cross-correlation beamforming: Ruigrok et al.
2017), as a function of the azimuth the waves come from and their horizontal slowness.

A plane wave of slowness vector p (pointing where it travels) reaches station j later than station i by p . (x_j - x_i),
the lag of its peak in their correlation (positive lags travel from station 1 to station 2).  The beam power is the sum
over the pairs of the correlation spectra advanced by that lag,

    B(p, f) = Re sum_ij C_ij(f) exp(i 2 pi f p . (x_j - x_i)) ,

the power of the delay-and-sum beam of the whitened records without their autocorrelations; summed over f in a band.
"""

import h5py
import numpy as np

from .geo import geodesic_km

FREQS = 16  # frequencies of a band
AZIMUTHS = np.arange(0.0, 360.0, 2.0)
CHUNK = 2000  # pairs read, and beam points computed, at a time


def offsets_km(lon, lat):
    """x (east), y (north) of points [n, 2] in km: distance and azimuth from their mean position (azimuthal
    equidistant), so that also an array of hundreds of kilometres keeps its shape."""
    d, az = geodesic_km(np.mean(lon), np.mean(lat), lon, lat)
    return np.c_[d * np.sin(np.radians(az)), d * np.cos(np.radians(az))]


def power(C, xy, f, slowness):
    """Beam power [slowness, AZIMUTHS] of the spectra C [nf, nsta, nsta] (row: station 1, column: station 2; 0 without
    data) of stations at xy (km), at the frequencies f; AZIMUTHS: where the waves come from."""
    a = np.radians(AZIMUTHS)
    p = -(slowness[:, None, None] * np.stack([np.sin(a), np.cos(a)], axis=-1)).reshape(-1, 2)
    delay = p @ xy.T
    out = np.zeros(len(p))
    C = C.astype(np.complex64)
    for Cf, fk in zip(C, f):
        for k in range(0, len(p), CHUNK):
            A = np.exp(2j * np.pi * fk * delay[k : k + CHUNK]).astype(np.complex64)
            out[k : k + CHUNK] += np.sum((A.conj() @ Cf) * A, axis=1).real
    return out.reshape(len(slowness), -1)


def bands_power(path, rows, bands, v_slow):
    """{band: (slowness (s/km), power [slowness, AZIMUTHS], width of the main lobe (s/km))} of the pairs rows of a
    stack.h5, up to the slowness of v_slow (km/s); at least two samples per width of the main lobe, 1 / (f aperture), at
    most 240.  The width returned is that at the middle of the band."""
    with h5py.File(path, "r") as h:
        lag = (np.arange(h["ccf"].shape[1]) - h["ccf"].shape[1] // 2) / float(h.attrs["fs"])
        names = np.r_[h["sta1"][:][rows], h["sta2"][:][rows]]
        lon, lat = (np.r_[h[k + "1"][:][rows], h[k + "2"][:][rows]] for k in ("lon", "lat"))
        _, first, sta = np.unique(names, return_index=True, return_inverse=True)
        i, j = sta.reshape(2, -1)
        xy = offsets_km(lon[first], lat[first])
        f = {b: np.linspace(*b, FREQS) for b in bands}
        C = {b: np.zeros((FREQS, len(xy), len(xy)), complex) for b in bands}
        for k in range(0, len(rows), CHUNK):
            s = slice(k, k + CHUNK)
            x = h["ccf"][rows[s]].astype(np.float64)
            for b in bands:
                C[b][:, i[s], j[s]] = (x @ np.exp(-2j * np.pi * np.outer(lag, f[b]))).T
    aperture = float(np.hypot(*(xy.max(axis=0) - xy.min(axis=0))))
    out = {}
    for b in bands:
        n = int(np.clip(2 * b[1] * aperture / v_slow, 60, 240))
        slowness = np.linspace(0, 1 / v_slow, n + 1)
        out[b] = slowness, power(C[b], xy, f[b], slowness), 1 / (np.mean(b) * aperture)
    return out
