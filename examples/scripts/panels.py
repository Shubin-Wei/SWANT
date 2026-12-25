"""What the figures of the examples share: the style, slices of a model, and the numbers of a recovered model."""

import arrays
import matplotlib.pyplot as plt
import model3d as D
import numpy as np

from swant import api
from swant.plotting.style import PERTURBATION

plt.rcParams.update(
    {
        "font.family": "STIXGeneral",
        "mathtext.fontset": "stix",
        "font.size": 10,
        "axes.titlesize": 10,
        "legend.fontsize": 8.5,
        "axes.linewidth": 0.8,
        "savefig.dpi": 220,
    }
)


def title(ax, letter, text):
    ax.set_title(r"$\bf{(%s)}$ %s" % (letter, text), loc="left")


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


def slice_map(ax, x, y, values, lim, stations, cmap=PERTURBATION):
    """A map slice [x, y], drawn between the nodes by linear interpolation, over the area of the stations."""
    im = ax.pcolormesh(x, y, values.T, cmap=cmap, vmin=-lim, vmax=lim, shading="gouraud", rasterized=True)
    ax.plot(*stations.T, "^", ms=3, mfc="none", mec="k", mew=0.5)
    r = np.abs(stations).max() + 0.3
    ax.set(aspect="equal", xlim=(-r, r), ylim=(-r, r), xticks=(-4, 0, 4), yticks=(-4, 0, 4))
    return im


def true_and_found(fig, spec, letters, axes, true, found, depths, lim, stations, label="dVs (%)"):
    """Two rows of map slices at the nodes nearest depths: true(x, y, z) and the values found [x, y, depth] at the
    nodes axes = (x, y, depth), on one colour scale in the last column of the grid spec [2, len(depths) + 1]."""
    x, y, z = axes
    fine = np.linspace(-6, 6, 241)
    for column, depth in enumerate(depths):
        k = int(np.argmin(np.abs(z[:-1] - depth)))
        rows = (
            ("true", fine, fine, true(*np.meshgrid(fine, fine, indexing="ij"), z[k])),
            ("SWANT", x, y, found[:, :, k]),
        )
        for row, (name, p, q, v) in enumerate(rows):
            ax = fig.add_subplot(spec[row, column])
            im = slice_map(ax, p, q, v, lim, stations)
            title(ax, letters[len(depths) * row + column], "%s, %g km" % (name, z[k]))
            ax.tick_params(labelbottom=row == 1, labelleft=column == 0)
            ax.set(xlabel="East (km)" if row else "", ylabel="" if column else "North (km)")
    fig.colorbar(im, cax=fig.add_subplot(spec[:, -1]), extend="both").set_label(label)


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
