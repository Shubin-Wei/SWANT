"""Moving circular subarrays for F-J references of areal arrays.

As in Wang et al. (2020, sec. 2), use overlapping subarrays with at least ten
stations. The aperture varies with wavelength (Soergel et al. 2022, sec. 3.1.2);
enlarge it only where needed to meet the number of stations. The ridge and
frequency smoothing are those of the local reference for a line.
"""

import numpy as np

from . import fj, local_reference
from .geo import km_per_degree, nearest_neighbour_km

MIN_STATIONS = 10


def grids(coords, use):
    """Regular geographic nodes and the circular apertures in local km."""
    points = np.r_[np.c_[coords["lon1"], coords["lat1"]], np.c_[coords["lon2"], coords["lat2"]]]
    stations, indices = np.unique(points, axis=0, return_inverse=True)
    first, second = np.ravel(indices).reshape(2, -1)[:, use]
    active = np.unique(np.r_[first, second])
    spacing = local_reference.NODE_SPACINGS * np.median(nearest_neighbour_km(*stations[active].T))
    scale = np.array(km_per_degree(stations[:, 1].mean()))
    lo, hi = stations.min(axis=0), stations.max(axis=0)
    n = np.maximum(2, np.rint((hi - lo) * scale / spacing).astype(int) + 1)
    lon, lat = (np.linspace(a, b, k) for a, b, k in zip(lo, hi, n))
    nodes = np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1).reshape(-1, 2)
    radii = np.linalg.norm((nodes[:, None, :] - stations[None, :, :]) * scale, axis=2)
    minimum = np.sort(radii[:, active], axis=1)[:, min(MIN_STATIONS, len(active)) - 1]
    reach = np.maximum(radii[:, first], radii[:, second])
    return lon, lat, stations, first, second, minimum, reach


def node_spectra(X, dist, freqs, c_scan, wavelengths, minimum, reach, first, second, width, stretch, kind="ZZ"):
    """Local spectra and actual window diameters [node, frequency]."""
    diameter = np.maximum(width * wavelengths[None, :], 2 * minimum[:, None])
    images = np.zeros((len(reach), len(freqs), len(c_scan)))
    for k, f in enumerate(freqs):
        r = dist if stretch is None else dist * stretch[:, k]
        use = (reach <= diameter[:, k, None] / 2 + 1e-9) & fj.apart(r)
        # The same Hankel/Bessel integrand for every window; only the trapezoidal weights differ.
        have = use.any(axis=0)
        r = r[have]
        pairs = use[:, have]
        kr = np.outer(r, 2 * np.pi * f / c_scan)
        kernel = 0.0
        for x, bessel, neumann in fj.components(X[have, k], kind):
            kernel = kernel + (x.real * r)[:, None] * bessel(kr)
            if np.iscomplexobj(X):
                kernel += (x.imag * r)[:, None] * neumann(kr)
        a, b = first[have], second[have]
        for i, selected in enumerate(pairs):
            rows = np.flatnonzero(selected)
            if len(np.unique(np.r_[a[rows], b[rows]])) < MIN_STATIONS or r[rows].max() < wavelengths[k]:
                continue
            image = np.maximum(local_reference._weights(r[rows]) @ kernel[rows], 0.0)
            images[i, k] = image / (image.max() or 1.0)
    return images, diameter


def curves(X, dist, coords, use, freqs, c_ref, u_ref, c_scan, width, log=print, stretch=None, kind="ZZ"):
    """Bilinear-grid local phase velocities; fall back on the array curve where no ridge was obtained."""
    lon, lat, stations, first, second, minimum, reach = grids(coords, use)
    defined = np.flatnonzero(np.isfinite(c_ref) & np.isfinite(u_ref))
    f = freqs[defined]
    curve = local_reference.hold_group_velocity(f, c_ref[defined], u_ref[defined])
    img, diameter = node_spectra(
        X[:, defined],
        dist,
        f,
        c_scan,
        curve / f,
        minimum,
        reach,
        first,
        second,
        width,
        None if stretch is None else stretch[:, defined],
        kind=kind,
    )
    local = local_reference.node_curves(img, c_scan, f, curve[0])
    # No spectrum at a frequency: do not interpret a smoothed/interpolated pick there as a local observation.
    local[~img.any(axis=-1)] = np.nan
    have = np.isfinite(local)
    log(
        "areal F-J reference: %d nodes (%d x %d); windows %g wavelengths, actual diameters %.3g-%.3g km; "
        "%d nodes with a ridge, %d using the array curve for at least one frequency; %d/%d local node frequencies"
        % (
            len(local),
            len(lon),
            len(lat),
            width,
            diameter.min(),
            diameter.max(),
            have.any(axis=1).sum(),
            (~have).any(axis=1).sum(),
            have.sum(),
            have.size,
        )
    )
    shape = (len(lon), len(lat), len(freqs))
    c, picked, windows = np.full(shape, np.nan), np.zeros(shape, bool), np.full(shape, np.nan)
    c[..., defined] = np.where(have, local, c_ref[defined]).reshape(len(lon), len(lat), -1)
    picked[..., defined] = have.reshape(len(lon), len(lat), -1)
    windows[..., defined] = diameter.reshape(len(lon), len(lat), -1)
    return dict(lon=lon, lat=lat, c=c, picked=picked, diameter=windows, stations=stations)
