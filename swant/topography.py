"""Surface-wave paths over topography (data.topography).

A surface wave follows the ground where the ground is smooth at the scale of its wavelength: its path is longer than the
path on the map, and a velocity taken with the distance on the map comes out too low by the same ratio.  As Hao et al.
(2024) and their program SurfATT, the elevation h is smoothed for every period with a Gaussian of the standard deviation
2.5 wavelengths / (2 pi) (the simulations of Köhler et al. 2012), and a step (dx, dy) on the map has the length on the ground

  ds^2 = dx^2 + dy^2 + (h_x dx + h_y dy)^2 = |d|^2 (1 + e.m.e),  m = grad h grad h^T, e = d / |d|.

swant disp takes this length for the distance of every pair and frequency, along the straight path; swant inv and swant
maps march their wave fronts with it (swant.inversion.dsurf_terrain).

Group velocities: the phase is the integral of k sqrt(1 + e.m.e), so its derivative with respect to the angular frequency has a term
of the change of m with frequency.  With 1 + e.m.e / 2 for the root and d ln(wavelength) / d ln(frequency) = -c / U,
the group delay is the integral of 1 / U over the lengths of m_U = m - d m / d ln(wavelength), without c or U in it.
"""

import h5py
import numpy as np
from numba import njit
from scipy.io import netcdf_file
from scipy.ndimage import gaussian_filter, map_coordinates

from .geo import km_per_degree
from .periods import by_period, told

SMOOTHING = 2.5 / (2 * np.pi)  # standard deviation of the Gaussian, in wavelengths
TRUSTED = 0.5  # in simulations a quarter of the effect was left above it (40 % at most), below it up to all
LOG_STEP = 0.05  # of the wavelength, for the derivative in m_U


class Topography:
    """An elevation grid: lon, lat (increasing, degrees), z [lat, lon] (km)."""

    def __init__(self, lon, lat, z):
        self.lon, self.lat = np.asarray(lon, float), np.asarray(lat, float)
        self.z = np.asarray(z, float)
        kx, ky = km_per_degree(self.lat.mean())
        self.dx, self.dy = kx * np.diff(self.lon[:2])[0], ky * np.diff(self.lat[:2])[0]

    def holds(self, lon, lat):
        return (
            self.lon[0] <= np.min(lon)
            and np.max(lon) <= self.lon[-1]
            and self.lat[0] <= np.min(lat)
            and np.max(lat) <= self.lat[-1]
        )

    def _phase_metric(self, wavelength):
        s = SMOOTHING * wavelength
        z = gaussian_filter(self.z, (s / self.dy, s / self.dx), mode="nearest")
        north, east = np.gradient(z, self.dy, self.dx)
        return np.array([east * east, east * north, north * north])

    def metric(self, wavelength, kind="phase"):
        """m for a wavelength (km), of phase or group times -> [3, lat, lon]: east-east, east-north, north-north."""
        if kind == "phase":
            return self._phase_metric(wavelength)
        longer, shorter = (self._phase_metric(wavelength * np.exp(s)) for s in (LOG_STEP, -LOG_STEP))
        return self._phase_metric(wavelength) - (longer - shorter) / (2 * LOG_STEP)

    def at(self, m, lon, lat):
        """The components of a metric at points, the value of the edge beyond the grid."""
        i = (np.asarray(lat) - self.lat[0]) / np.diff(self.lat[:2])[0]
        j = (np.asarray(lon) - self.lon[0]) / np.diff(self.lon[:2])[0]
        return np.array([map_coordinates(v, [i, j], order=1, mode="nearest") for v in m])

    def lengthening(self, m, coords):
        """Length on the ground over the length on the map of the straight paths coords (lon1, lat1, lon2, lat2 [n])."""
        lon1, lat1, lon2, lat2 = (np.asarray(coords[k], float) for k in ("lon1", "lat1", "lon2", "lat2"))
        kx, ky = km_per_degree(self.lat.mean())
        east, north = (lon2 - lon1) * kx, (lat2 - lat1) * ky
        i, di = (lat1 - self.lat[0]) * ky / self.dy, north / self.dy
        j, dj = (lon1 - self.lon[0]) * kx / self.dx, east / self.dx
        return _mean_stretch(m, i, j, di, dj, east, north, min(self.dx, self.dy))


@njit(cache=True)
def _mean_stretch(m, i, j, di, dj, east, north, step):
    """Mean of sqrt(1 + e.m.e) along the lines from the grid position (i, j) to (i + di, j + dj), at points about
    `step` km apart; m bilinear between its nodes."""
    out = np.ones(len(i))
    last_i, last_j = m.shape[1] - 2, m.shape[2] - 2
    for k in range(len(i)):
        r2 = east[k] ** 2 + north[k] ** 2
        if r2 == 0:
            continue
        a, b, c = east[k] ** 2 / r2, 2 * east[k] * north[k] / r2, north[k] ** 2 / r2
        n, total = int(np.sqrt(r2) / step) + 1, 0.0
        for q in range(n):
            y, x = i[k] + (q + 0.5) / n * di[k], j[k] + (q + 0.5) / n * dj[k]
            p, l = min(int(y), last_i), min(int(x), last_j)
            y, x = y - p, x - l
            w = (1 - y) * (1 - x), (1 - y) * x, y * (1 - x), y * x
            e = 0.0
            for f, v in ((a, m[0]), (b, m[1]), (c, m[2])):
                e += f * (w[0] * v[p, l] + w[1] * v[p, l + 1] + w[2] * v[p + 1, l] + w[3] * v[p + 1, l + 1])
            total += np.sqrt(1 + e)
        out[k] = total / n
    return out


def stretches(topography, coords, freqs, c):
    """Lengths on the ground over dist_km of the pairs coords -> (for the phase [pair, frequency], for the group);
    c [frequency]: the average phase velocity, which sets the wavelengths (NaN: the nearest one)."""
    ok = np.isfinite(c)
    wavelengths = np.interp(freqs, freqs[ok], c[ok]) / freqs
    return tuple(
        np.stack([topography.lengthening(topography.metric(w, kind), coords) for w in wavelengths], axis=1)
        for kind in ("phase", "group")
    )


def report(step, freqs, stretch, whole):
    """Say how much the paths [pair, frequency] are longer and from which frequency on the correction can be trusted:
    where the smoothed ground keeps at least TRUSTED of the extra length of the ground itself (whole [pair])."""
    step.say(
        "topography: paths longer on the ground by %.2f %% (median), %.2f %% at most"
        % tuple(100 * (v - 1) for v in (np.median(stretch), stretch.max()))
    )
    if whole.max() - 1 < 1e-6:
        return
    enough = (stretch - 1).mean(axis=0) >= TRUSTED * (whole - 1).mean()
    first = len(freqs) - int(np.argmin(np.r_[enough[::-1], False]))  # all frequencies from this one on
    f = float("%.3g" % freqs[first]) if first < len(freqs) else None
    rule = "from here up the smoothed ground keeps at least %g of the extra length of the ground itself" % TRUSTED
    step.derive("topography_trusted_from_hz", f, rule)
    if first:
        omitted = 100 * (whole - stretch[:, 0])
        step.say(
            "WARNING: at %s the waves are too long to follow most of the relief: the correction is not reliable there, and "
            "the phase velocities can be off by up to %.2f %% (median path), %.2f %% (roughest path), either way"
            % (
                "all frequencies"
                if f is None
                else "periods longer than " + told(f, True)
                if by_period(freqs)
                else "frequencies below %g Hz" % f,
                np.median(omitted),
                omitted.max(),
            )
        )


def read(path):
    """A NetCDF elevation grid (metres), as GMT writes it: coordinates lon/x and lat/y -> Topography."""
    if h5py.is_hdf5(path):
        with h5py.File(path, "r") as h:
            grid = {k: h[k][()] for k in h if isinstance(h[k], h5py.Dataset)}
    else:
        with netcdf_file(path, "r", mmap=False) as h:
            grid = {k: np.array(v[:]) for k, v in h.variables.items()}
    lon, lat = (next((grid[k] for k in names if k in grid), None) for names in (("lon", "x"), ("lat", "y")))
    z = next((v for v in grid.values() if np.ndim(v) == 2), None)
    if lon is None or lat is None or z is None or z.shape != (len(lat), len(lon)):
        raise ValueError("%s: a NetCDF grid of elevations z(lat, lon) in metres is needed (e.g. gmt grdcut)" % path)
    if lat[0] > lat[-1]:
        lat, z = lat[::-1], z[::-1]
    if not np.isfinite(z).all():
        raise ValueError("%s has points without an elevation" % path)
    return Topography(lon, lat, np.asarray(z, float) / 1000.0)
