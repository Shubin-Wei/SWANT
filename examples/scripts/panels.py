"""What the figures of the examples share: slices of a model beside the truth, and the numbers of a recovered model.
The colours, the type and the sheets of panels are those of swant.plotting.style."""

import arrays
import model3d as D
import numpy as np

from swant import api
from swant.plotting import style
from swant.plotting.style import CHANGE, INK

style.apply(9)


def log_ticks(ax, lo, hi):
    ticks = [t for t in (0.2, 0.3, 0.5, 1, 2, 5, 10, 20) if lo <= t <= hi]
    ax.set_xscale("log")
    ax.set_xticks(ticks, ["%g" % t for t in ticks])
    ax.set_xticks([], minor=True)


def grid_km(lon, lat):
    """The axes of a model in km east and north of the centre of the array."""
    x = arrays.to_xy(lon, np.full(len(lon), arrays.LAT0))[:, 0]
    return x, arrays.to_xy(np.full(len(lat), arrays.LON0), lat)[:, 1]


def percent(v, x, y, depth, data):
    """The recovered values v [x, y, depth] in percent of the median at their depth over the nodes with data (DWS > 0)
    outside the structures (less than 1 % true anomaly): the velocity the true perturbations are relative to, as the
    inversion recovers it.  The median of all nodes is lowered by the basin, which would show the ground beside it as
    fast; the fixed half-space, which has no data, is left out: [x, y, depth - 1]."""
    v, data = v[:, :, :-1], data[:, :, :-1]
    outside = np.abs(D.anomaly(*np.meshgrid(x, y, depth[:-1], indexing="ij"))) < 0.01
    return 100 * (v / np.nanmedian(np.where(outside & data, v, np.nan), axis=(0, 1)) - 1)


def fit(true, found, use):
    """Correlation of the recovered with the true values at the nodes use, and the slope (the share of the amplitude
    recovered); NaN where there is nothing to recover."""
    t, f = true[use], found[use]
    if np.std(t) < 0.5:
        return np.nan, np.nan
    return np.corrcoef(t, f)[0, 1], np.polyfit(t, f, 1)[0]


def slice_map(ax, x, y, values, lim, stations, cmap=CHANGE):
    """A map slice [x, y] over the area of the stations."""
    r = np.abs(stations).max() + 0.3
    return style.map_panel(ax, x, y, values, cmap, (-lim, lim), stations, (-r, r, -r, r))


def outline(ax, field, levels=(-5, 5)):
    """The edges of the true structures: field(x, y) at the levels (%), dashed."""
    fine = np.linspace(-8.5, 8.5, 341)
    ax.contour(fine, fine, field(*np.meshgrid(fine, fine, indexing="ij")).T, levels=levels, colors=INK,
               linestyles="dashed", linewidths=0.7)  # fmt: skip


def true_and_found(axes, true, found, depths, lim, stations, label="Change of Vs (%)"):
    """A figure of two rows of map slices at the nodes nearest depths: true(x, y, z) and the values found [x, y, depth]
    at the nodes axes = (x, y, depth), on one colour scale."""
    x, y, z = axes
    fine = np.linspace(-8.5, 8.5, 341)
    fig, axs, cax = style.sheet(2, len(depths), foot=True)
    for column, depth in enumerate(depths):
        k = int(np.argmin(np.abs(z[:-1] - depth)))
        rows = (
            ("True", fine, fine, true(*np.meshgrid(fine, fine, indexing="ij"), z[k])),
            ("SWANT", x, y, found[:, :, k]),
        )
        for row, (name, p, q, v) in enumerate(rows):
            ax = axs[row, column]
            im = slice_map(ax, p, q, v, lim, stations)
            if row:
                outline(ax, lambda x, y, z=z[k]: true(x, y, z))
            style.title(ax, "abcdefgh"[len(depths) * row + column], "%s, %g km" % (name, z[k]))
            style.km_axes(ax, row == 1, column == 0)
    style.colorbar(im, cax, label)
    return fig


def save(fig, figure, part=""):
    """figure.png, or figure_part.png."""
    print("figure: %s" % style.save(fig, figure.removesuffix(".png") + ("_" + part if part else "")))


def recovery(cfg):
    """The model of swant inv for the quick array against the true one -> (x, y, depth, the perturbation found (%) [x,
    y, depth], rows [depth, correlation, slope] of the depths with structures)."""
    lon, lat, depth, values = api.read_model(cfg)
    x, y = grid_km(lon, lat)
    data = values["dws"] > 0
    found = percent(values["vs_kms"], x, y, depth, data)
    at = np.meshgrid(x, y, indexing="ij")
    rows = [(z, *fit(100 * D.anomaly(*at, z), found[:, :, k], data[:, :, k])) for k, z in enumerate(depth[:-1])]
    return x, y, depth, found, np.array([r for r in rows if np.isfinite(r[1])])


def true_percent(x, y, z):
    """The true Vs perturbation (%) of the model with structures."""
    return 100 * D.anomaly(x, y, z)
