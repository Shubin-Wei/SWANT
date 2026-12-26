"""The numbers behind the figures: whether an axis shows periods or frequencies and its labels, the ranges of the colours,
and models on finer points for drawing."""

import numpy as np
from scipy.interpolate import PchipInterpolator, RectBivariateSpline

from ..geo import nice_number

PERIOD_HZ = 1.0  # figures of bands whose middle is below this show periods
HALVES = 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0  # x 10^n, the half widths of the colour ranges


def by_period(f):
    """Whether values at the frequencies f (Hz; or the ends of a band) are drawn against period: when the middle of the band
    (on a logarithmic axis) is below 1 Hz.  Long-period (regional) surface waves are described by their period, those of
    local arrays by their frequency."""
    return bool(np.sqrt(np.min(f) * np.max(f)) < PERIOD_HZ)


def abscissa(f):
    """The frequencies f (Hz) as the x values of axes.band_axis: periods (s) when by_period."""
    f = np.asarray(f, float)
    return 1 / f if by_period(f) else f


def band_text(lo, hi, period):
    """A band lo-hi (Hz) for titles: "5\u201310 s" (period) or "1\u20132 Hz (0.5\u20131 s)"."""
    t = "%g\u2013%g s" % (float("%.2g" % (1 / hi)), float("%.2g" % (1 / lo)))
    return t if period else "%g\u2013%g Hz (%s)" % (float("%.3g" % lo), float("%.3g" % hi), t)


def nice_log_ticks(lo, hi):
    """1, 2, 5 x 10^n within [lo, hi]; 1-9 x 10^n when that leaves fewer than three."""
    for subs in ((1, 2, 5), range(1, 10)):
        t = [m * 10.0**e for e in range(int(np.floor(np.log10(lo))) - 1, int(np.ceil(np.log10(hi))) + 1) for m in subs]
        t = [v for v in t if lo * 0.999 <= v <= hi * 1.001]
        if len(t) >= 3:
            return t
    return t


def velocity_range(*fields):
    """Colour range of absolute velocities, for all the fields drawn with it (a true and a recovered map, say): 98 % of
    the values, ends rounded outwards.  The median, which is the ground most of a map consists of, stays in the middle
    third of the colours, where they are light: the side of the few values is made half as wide as the other at least."""
    v = np.concatenate([np.ravel(f)[np.isfinite(np.ravel(f))] for f in fields])
    lo, middle, hi = np.percentile(v, (1, 50, 99))
    if hi <= lo:  # one velocity everywhere
        return float(0.99 * lo), float(1.01 * lo)
    lo, hi = min(lo, middle - (hi - middle) / 2), max(hi, middle + (middle - lo) / 2)
    step = nice_number((hi - lo) / 10, "nearest", (1.0, 2.0, 5.0))
    return float("%.6g" % (step * np.floor(lo / step))), float("%.6g" % (step * np.ceil(hi / step)))


def change_range(*fields):
    """Colour range of a signed quantity, the same on both sides of 0: 10 % wider than 98 % of the values need, rounded."""
    v = np.concatenate([np.abs(np.ravel(f)[np.isfinite(np.ravel(f))]) for f in fields])
    half = nice_number(1.1 * np.percentile(v, 98), "up", HALVES)
    return -half, half


def smooth(x, y, v, n=400):
    """The nodes v [x, y] on n x n points for drawing: cubic splines through the values of the nodes, kept within their
    extremes.  Only for the picture; numbers are computed from the nodes."""
    p, q = np.linspace(x[0], x[-1], n), np.linspace(y[0], y[-1], n)
    order = min(3, len(x) - 1), min(3, len(y) - 1)
    return p, q, np.clip(RectBivariateSpline(x, y, v, kx=order[0], ky=order[1])(p, q), v.min(), v.max())


def along(x, y, depth, v, start, end, zmax, n=(500, 240)):
    """The model v [x, y, depth] under the straight line start-end (x, y) -> (points of the line [n, 2], depths,
    values [n, depths]): splines through the nodes of each depth, monotone between the depths."""
    at = np.linspace(start, end, n[0])
    layers = [
        np.clip(RectBivariateSpline(x, y, v[:, :, k])(*at.T, grid=False), v[:, :, k].min(), v[:, :, k].max())
        for k in range(len(depth))
    ]
    z = np.linspace(depth[0], zmax, n[1])
    return at, z, PchipInterpolator(depth, np.array(layers))(z).T
