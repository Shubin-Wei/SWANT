"""Figure of swant orient (5_orientation/figures/orientation.png), from the files in its data/:

(a) the stations with the direction in which their north channel really points, taking the most common one as north;
    red: a station that needs a look, with its name
(b) the turns and their standard errors, sorted
(c) the products of the pairs, turned back by the angles, against distance over wavelength, and J0: how well the noise
    behaves as the method assumes (medians and 16-84 % of the pairs, a colour per band)
"""

import h5py
import numpy as np
from scipy.special import j0

from ..geo import local_xy_km
from . import style
from .style import plt

NAMED = 12  # names written at most


def make(cfg, step):
    table = np.genfromtxt(
        step.path("orientation.csv"), delimiter=",", names=True, dtype=None, encoding=None, ndmin=1, usecols=range(9)
    )
    bands = np.genfromtxt(step.path("bands.csv"), delimiter=",", names=True, ndmin=1)
    style.apply(0.95)
    fig = plt.figure(figsize=(12.5, 7.2), layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=(1.15, 1))
    listed = table["check"] != ""
    _map(fig.add_subplot(grid[:, 0]), table, listed)
    _turns(fig.add_subplot(grid[0, 1]), table, listed)
    with h5py.File(step.path("products.h5"), "r") as h:
        _products(fig.add_subplot(grid[1, 1]), h["r_over_wavelength"][:], h["product"][:], bands)
    style.save(fig, step.fig("orientation"), int(cfg["plots"]["dpi"]))


def _map(ax, table, listed):
    x, y = local_xy_km(table["lon"], table["lat"])
    known = np.isfinite(table["turn_deg"])
    a = np.radians(np.where(known, table["turn_deg"], 0))
    size = 0.9 * max(np.ptp(x), np.ptp(y)) / np.sqrt(len(x))
    for q, color, order in ((known & ~listed, style.BLUE, 2), (known & listed, style.RED, 3)):
        ax.quiver(x[q], y[q], size * np.sin(a[q]), size * np.cos(a[q]), color=color, angles="xy", scale_units="xy",
                  scale=1, width=0.004, zorder=order)  # fmt: skip
        ax.plot(x[q], y[q], "o", color=color, ms=3.5, zorder=order)
    ax.plot(x[~known], y[~known], "o", mfc="w", mec=style.RED, ms=5)
    if listed.sum() <= NAMED:
        for k in np.flatnonzero(listed):
            ax.annotate(
                table["station"][k], (x[k], y[k]), (6, -11), textcoords="offset points", fontsize=10, color=style.RED
            )
    ax.set_aspect("equal")
    ax.margins(0.08)
    ax.set_xlabel("East (km)")
    ax.set_ylabel("North (km)")
    ax.set_title("(a) direction of the north channels; red: needs a look (%d)" % listed.sum(), loc="left", fontsize=13)


def _turns(ax, table, listed):
    order = np.argsort(table["turn_deg"])
    n = np.arange(1, len(order) + 1)
    for q, color in ((~listed[order], style.BLUE), (listed[order], style.RED)):
        ax.errorbar(n[q], table["turn_deg"][order][q], table["error_deg"][order][q], fmt="o", color=color, ms=3.5, lw=1)
    ax.axhline(0, color=style.GREY, lw=0.8)
    ax.set_xlabel("Station, by turn")
    ax.set_ylabel("Turn (\u00b0, clockwise)")
    ax.set_title("(b) turns and standard errors", loc="left", fontsize=13)


def _products(ax, x, product, bands):
    edges = np.linspace(0, 1.0, 21)
    middle = 0.5 * (edges[1:] + edges[:-1])
    used = bands["g"] > 0
    for color, k in zip(plt.cm.viridis(np.linspace(0, 0.9, used.sum())), np.flatnonzero(used)):
        which = np.digitize(x[k], edges) - 1
        cells = [n for n in range(len(middle)) if (which == n).sum() >= 5]
        if cells:
            p = np.array([np.nanpercentile(product[k][which == n], [16, 50, 84]) for n in cells]) / bands["g"][k]
            label = "%.2g\u2013%.2g Hz" % (bands["fmin_hz"][k], bands["fmax_hz"][k])
            ax.errorbar(middle[cells], p[:, 1], [p[:, 1] - p[:, 0], p[:, 2] - p[:, 1]], fmt="o-", color=color, ms=3.5, lw=1,
                        label=label)  # fmt: skip
    r = np.linspace(0, 1, 200)
    ax.plot(r, j0(2 * np.pi * r), "k--", lw=1.5, label="$J_0(kr)$")
    ax.axhline(0, color=style.GREY, lw=0.8)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Distance / wavelength")
    ax.set_ylabel("Product of two stations / $g$")
    ax.legend(fontsize=10, ncols=2)
    ax.set_title("(c) products after turning the records back", loc="left", fontsize=13)
