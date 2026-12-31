"""A reference phase-velocity curve for every pair of a line, from local F-J spectra (disp.fj_window_wavelengths).

One curve for the whole array is off the truth of many pairs where the velocity changes strongly along the line, and
the cycle count is then wrong however good the curve is.  Here the F-J spectrum is taken in windows moved along the
line, of the pairs inside the window only, the usual way to follow lateral changes with surface waves (active lines:
Hayashi & Suzuki 2004, SWIP, Pasquet & Bodet 2017; noise on a dense array: moving subarrays, Wang et al. 2020).  The
window is a fixed number of wavelengths of the array's curve at every frequency, so that it narrows with frequency
(frequency-dependent windows: Vignoli et al. 2016): long enough to tell velocities apart, and short enough to stay
local at high frequency.  At each node one continuous ridge is followed upwards from
the array's curve at the lowest frequency, where the long waves see little of the lateral change.  A pair's
reference is the phase slowness of the nodes averaged along its path (Woodhouse & Dziewonski 1984).
Only the correlations are used, no model.
"""

import numpy as np

from . import fj
from .geo import local_xy_km

MIN_PAIRS = 30  # a window holding fewer takes the pairs nearest to its centre
NODE_SPACINGS = 2  # distance between the nodes in station spacings


def positions(coords):
    """Coordinates (km) of both stations of the pairs along the line, its principal axis -> (first, second)."""
    n = len(coords["lon1"])
    xy = np.c_[local_xy_km(np.r_[coords["lon1"], coords["lon2"]], np.r_[coords["lat1"], coords["lat2"]])]
    axis = np.linalg.svd(xy - xy.mean(axis=0), full_matrices=False)[2][0]
    s = (xy - xy.mean(axis=0)) @ axis
    return s[:n], s[n:]


def hold_group_velocity(freqs, c, u):
    """The curve (c, u) up to where c starts to rise with frequency (the F-J ridge is lost there), continued with the
    group velocity reached: k = k0 + 2 pi (f - f0) / u0.  It sets the window lengths, not the picks."""
    up = np.flatnonzero(u >= c)
    j = max(1, int(up[0]) - 1) if up.size else len(freqs) - 1
    out = c.copy()
    out[j + 1 :] = freqs[j + 1 :] / (freqs[j] / c[j] + (freqs[j + 1 :] - freqs[j]) / u[j])
    return out


def _weights(dist):
    """Trapezoidal weights of the F-J integral over sorted distances, pairs at one distance averaged (fj.fj_integral)."""
    r, inv, count = np.unique(np.round(dist, 6), return_inverse=True, return_counts=True)
    if len(r) < 2:
        return np.zeros(len(dist))
    step = np.diff(r)
    return (0.5 * (np.r_[step, 0.0] + np.r_[0.0, step]) / count)[inv]


def node_spectra(
    X, dist, first, second, nodes, freqs, wavelengths, c_scan, n_wavelengths, stretch=None, kind="ZZ", span=None
):
    """Modified or classic F-J spectra (X complex or real) of the windows centred on the nodes, moved inwards at the
    ends of the line -> [node, frequency, velocity], each row scaled to its largest value.  stretch [pair, frequency]:
    the distances on the ground over dist (swant.topography).  If supplied, span receives the along-line extent
    of the selected pairs [node, frequency], including the fallback to the nearest pairs."""
    lo, hi = np.minimum(first, second), np.maximum(first, second)
    ends = lo.min(), hi.max()
    order = np.argsort(dist, kind="stable")
    if np.iscomplexobj(X):
        order = order[fj.apart(dist[order])]
    X, dist, lo, hi = X[order], dist[order], lo[order], hi[order]
    ground = None if stretch is None else dist[:, None] * stretch[order]
    out = np.zeros((len(nodes), len(freqs), len(c_scan)))
    for k, f in enumerate(freqs):
        width = n_wavelengths * wavelengths[k]
        reach = max(width, dist[min(MIN_PAIRS, len(dist)) - 1]) * (1 + 1e-6)
        n = int(np.searchsorted(dist, reach, side="right"))
        r = dist if ground is None else ground[:, k]
        kr = np.outer(r[:n], 2 * np.pi * f / c_scan)
        kernel = 0.0
        for x, bessel, neumann in fj.components(X[:n, k], kind):  # one, or TT and RR of Love waves
            kernel = kernel + (x.real * r[:n])[:, None] * bessel(kr)
            if np.iscomplexobj(X):
                kernel += (x.imag * r[:n])[:, None] * neumann(kr)
        for i, x in enumerate(nodes):
            start = min(max(x - width / 2, ends[0]), max(ends[0], ends[1] - width))
            rows = np.flatnonzero((lo[:n] >= start - 1e-6) & (hi[:n] <= start + width + 1e-6))
            if rows.size < MIN_PAIRS:
                rows = np.sort(np.argsort(np.abs(0.5 * (lo[:n] + hi[:n]) - x), kind="stable")[:MIN_PAIRS])
            if rows.size > 1:
                if span is not None:
                    span[i, k] = hi[rows].max() - lo[rows].min()
                image = np.maximum(_weights(r[rows]) @ kernel[rows], 0.0)
                out[i, k] = image / (image.max() or 1.0)
    return out


def node_curves(images, c_scan, freqs, c_start, picks_out=None):
    """The continuous ridge of each node from c_start at the lowest frequency, smoothed (fj.trace, fj.smooth_curve);
    frequencies without a pick: NaN.  picks_out, if supplied, receives the raw ridge picks before smoothing."""
    out = np.full(images.shape[:2], np.nan)
    for i, img in enumerate(images):
        picks, _ = fj.trace(img, c_scan, freqs, [(freqs[0], c_start)], every_row=True)
        if picks_out is not None:
            picks_out[i] = picks
        if np.isfinite(picks).sum() >= 3:
            out[i] = fj.smooth_curve(freqs, picks)
    return out


def path_average(first, second, nodes, curves):
    """Phase slowness of the node curves [node, frequency], linear between the nodes, averaged from the first to the
    second station -> phase velocity [pair, frequency]."""
    x = np.linspace(nodes[0], nodes[-1], 20 * (len(nodes) - 1) + 1)
    lo, hi = np.minimum(first, second), np.maximum(first, second)
    out = np.empty((len(lo), curves.shape[1]))
    for k in range(curves.shape[1]):
        s = np.interp(x, nodes, 1.0 / curves[:, k])
        integral = np.r_[0.0, np.cumsum(0.5 * (s[1:] + s[:-1]) * np.diff(x))]
        out[:, k] = (hi - lo) / (np.interp(hi, x, integral) - np.interp(lo, x, integral))
    return out


def pair_curves(
    X, dist, coords, use, freqs, c_ref, u_ref, c_scan, n_wavelengths, log=print, stretch=None, kind="ZZ", local=None
):
    """Reference phase velocity [pair of the stack, frequency] of a line.  X, dist: spectra (fj.stack_spectra) and
    distances of the pairs `use` (those with data); c_ref, u_ref: the array's curve, NaN where it is not defined, and
    so is the result; a node without a ridge takes the array's curve.  stretch: see node_spectra.
    local, if supplied, receives the spectra and the node curves used for the path averages, on the defined frequencies."""
    first, second = positions(coords)
    sites = np.unique(np.round(np.r_[first, second], 6))
    spacing = NODE_SPACINGS * np.median(np.diff(sites))
    nodes = np.linspace(sites[0], sites[-1], max(2, int(round(np.ptp(sites) / spacing)) + 1))
    defined = np.flatnonzero(np.isfinite(c_ref) & np.isfinite(u_ref))
    f = freqs[defined]
    curve = hold_group_velocity(f, c_ref[defined], u_ref[defined])
    span = np.full((len(nodes), len(f)), np.nan) if local is not None else None
    images = node_spectra(
        X[:, defined], dist, first[use], second[use], nodes, f, curve / f, c_scan, n_wavelengths,
        None if stretch is None else stretch[:, defined], kind=kind, span=span,
    )  # fmt: skip
    picks = np.full(images.shape[:2], np.nan) if local is not None else None
    curves = node_curves(images, c_scan, f, curve[0], picks_out=picks)
    log(
        "local F-J reference: windows of %g wavelengths at %d nodes %.3g km apart; ridge followed at %.0f %% of the "
        "node frequencies" % (n_wavelengths, len(nodes), nodes[1] - nodes[0], 100 * np.isfinite(curves).mean())
    )
    picked = np.isfinite(curves)
    curves = np.where(picked, curves, curve)
    if local is not None:
        # Project the geographic coordinates onto the very same axis as positions(), without another SVD.
        s = np.r_[first, second]
        geographic = {}
        for key in ("lon", "lat"):
            values = np.r_[coords[key + "1"], coords[key + "2"]]
            mean = values.mean()
            geographic[key] = mean + nodes * (s @ (values - mean)) / (s @ s)
        local.update(
            position_km=nodes - nodes[0],
            **geographic,
            freqs=f,
            c=curves,
            picked=picked,
            picks=picks,
            array_c=c_ref[defined],
            window_km=n_wavelengths * (curve / f),
            span_km=span,
            image=images.astype(np.float32),
        )
    out = np.full((len(first), len(freqs)), np.nan)
    out[:, defined] = path_average(first, second, nodes, curves)
    return out
