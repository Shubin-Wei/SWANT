"""Spatial consistency of phase travel times (Bensen et al. 2008, section 3).

An overly smooth straight-ray slowness map at each frequency predicts travel
times for the accepted paths. Reject residuals more than three standard deviations
from their median, the standard deviation taken robustly as 1.4826 x the median absolute
deviation (as surfpy's tomography QC): the RMS of Bensen et al. (2008) is inflated by the
very outliers it is to find. Then retain one consecutive segment per pair. This can expose wrong phase
cycles shared by every jackknife subset.
"""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsmr
from scipy.spatial import cKDTree

from .dispersion import REASONS, accepted, one_run
from .geo import local_xy_km
from .periods import by_period, told, told_band
from .signal import runs_of

MIN_PAIRS = 10  # at a frequency, to test it


def ray_matrix(start, end, distances, spacing):
    """Path lengths on a coarse bilinear grid, integrated at midpoints no farther than half a grid step apart."""
    origin = np.minimum(start.min(axis=0), end.min(axis=0))
    start, end = (start - origin) / spacing, (end - origin) / spacing
    shape = np.maximum(2, np.ceil(np.maximum(start.max(axis=0), end.max(axis=0))).astype(int) + 1)
    n = np.maximum(1, np.ceil(2 * np.linalg.norm(end - start, axis=1)).astype(int))
    rows = np.repeat(np.arange(len(n)), n)
    j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    xy = start[rows] + ((j + 0.5) / n[rows])[:, None] * (end - start)[rows]
    lo = np.minimum(xy.astype(int), shape - 2)
    frac = xy - lo
    columns, values = [], []
    for di in (0, 1):
        for dj in (0, 1):
            weight = (frac[:, 0] if di else 1 - frac[:, 0]) * (frac[:, 1] if dj else 1 - frac[:, 1])
            columns.append((lo[:, 0] + di) * shape[1] + lo[:, 1] + dj)
            values.append(weight * distances[rows] / n[rows])
    values = np.concatenate(values)
    rows = np.tile(rows, 4)
    cols = np.concatenate(columns)
    nonzero = values != 0
    # Only include vertices reached by a ray, including on a line.
    nodes, col = np.unique(cols[nonzero], return_inverse=True)
    return coo_matrix((values[nonzero], (rows[nonzero], col)), shape=(len(start), len(nodes))).tocsr()


def coverage(freqs, pairs, nodes, rejected):
    """The log line of the test: pairs with a velocity and nodes of the map (0: none made) at every frequency."""
    period = by_period(freqs)

    def where(at):
        return ", ".join(
            told(freqs[a], period) if b - a == 1 else told_band(freqs[a], freqs[b - 1], period) for a, b in runs_of(at)
        )

    few = (pairs > 0) & (nodes == 0)
    no_spare = (nodes > 0) & (nodes >= pairs)
    tested = (nodes > 0) & (nodes < pairs)
    text = "  %d of %d frequencies with phase velocities tested, %d values rejected"
    text %= tested.sum(), (pairs > 0).sum(), rejected
    if tested.any():
        k = np.flatnonzero(tested)[np.argmin((pairs - nodes)[tested])]
        text += "; fewest pairs to spare: %d for %d map nodes at %s" % (pairs[k], nodes[k], told(freqs[k], period))
    if few.any():
        text += "; NOT tested, fewer than %d pairs: %d frequencies, %s" % (MIN_PAIRS, few.sum(), where(few))
    if no_spare.any():
        text += "; NOT tested, no more pairs than map nodes: %d frequencies, %s" % (no_spare.sum(), where(no_spare))
    return text


def reject_phase_outliers(m, coords, distances, freqs, min_points, say=lambda text: None):
    """Reject spatially inconsistent c, with a smooth map on a grid of at least one wavelength and two station spacings.
    say: told which frequencies could not be tested, and why."""
    ok = accepted(m["reason"], m["c"])
    have = ok.any(axis=1)
    if not have.any():
        return
    lon = np.r_[coords["lon1"][have], coords["lon2"][have]]
    lat = np.r_[coords["lat1"][have], coords["lat2"][have]]
    x, y = local_xy_km(lon, lat)
    start, end = np.split(np.c_[x, y], 2)
    sites = np.unique(np.r_[start, end], axis=0)
    spacing = np.median(cKDTree(sites).query(sites, k=2)[0][:, 1])
    bad = np.zeros_like(ok)
    nodes = np.zeros(len(freqs), int)  # of the map; 0: too few pairs for one
    for k, f in enumerate(freqs):
        good = ok[:, k]
        if good.sum() < MIN_PAIRS:
            continue
        c = m["c"][good, k]
        ref = np.median(c)
        d = distances[good]
        A = ray_matrix(start[good[have]], end[good[have]], d, max(2 * spacing, ref / f))
        nodes[k] = A.shape[1]
        if A.shape[1] >= len(c):
            continue  # no redundant paths with which to test the map
        target = d / c - d / ref
        slowness = lsmr(A, target, atol=1e-8, btol=1e-8)[0]
        residual = target - A @ slowness
        dev = np.abs(residual - np.median(residual))
        bad[good, k] = dev > 3 * 1.4826 * np.median(dev)  # three robust standard deviations
    say(coverage(np.asarray(freqs), ok.sum(axis=0), nodes, int(bad.sum())))
    m["reason"][bad] |= REASONS["tomographic_residual"]
    for q in np.flatnonzero(bad.any(axis=1)):
        one_run(accepted(m["reason"][q], m["c"][q]), m["snr"][q], min_points, m["reason"][q])
