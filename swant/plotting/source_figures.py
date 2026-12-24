"""Figure of swant sources (5_sources/figures/sources.png), from the files in its data/.  For every band:

above  how well the correlations fit a source at every point (B); triangles: stations; white cross: a source or scatterer
       above the limit, numbered as in sources.csv, with its focal spot (line: B of a single source there is one half),
       or an arrow towards it when its distance is not resolved
below  the same measure for plane waves against the azimuth they come from, and the best points inside and beside the array
"""

import os

import h5py
import numpy as np

from . import style
from .style import plt

INSIDE, BESIDE = "#d62728", "#7b3294"
COLUMNS = 4  # of bands side by side


def make(cfg, step):
    draw(step.path(), step.fig("sources"), int(cfg["plots"]["dpi"]))


def draw(data, out, dpi):
    bands, sources = (
        np.genfromtxt(os.path.join(data, name + ".csv"), delimiter=",", names=True, dtype=None, encoding=None, ndmin=1)
        for name in ("bands", "sources")
    )
    style.apply(0.95)
    ncol = min(COLUMNS, len(bands))
    nrow = -(-len(bands) // ncol)
    fig = plt.figure(figsize=(4.3 * ncol + 0.4, 7.4 * nrow), layout="constrained")
    grid = fig.subplots(2 * nrow, ncol, squeeze=False, height_ratios=(2.1, 1) * nrow)
    with h5py.File(os.path.join(data, "maps.h5"), "r") as h:
        for n, row in enumerate(bands):
            top, below = grid[2 * (n // ncol) : 2 * (n // ncol) + 2, n % ncol]
            g = h["band%d" % row["band"]]
            _map(fig, top, g, h["xy_km"][:], sources[sources["band"] == row["band"]])
            top.set_title(
                "(%s) %s"
                % (
                    chr(97 + n),
                    style.band_text(row["fmin_hz"], row["fmax_hz"], style.by_period(bands["fmax_hz"].max())),
                ),
                loc="left",
                fontsize=13,
            )
            _azimuths(below, g, row)
    for ax in grid.ravel():
        if not ax.has_data():
            ax.remove()
    style.save(fig, out, dpi)


def _map(fig, ax, g, stations, sources):
    axis, b = g["axis_km"][:], g["b"][:]
    image = ax.pcolormesh(axis, axis, b, cmap=style.ENERGY, vmin=0, vmax=b.max(), shading="gouraud", rasterized=True)
    ax.plot(*stations.T, "^", color="0.25", ms=4, mec="w", mew=0.4)
    halo = dict(boxstyle="round,pad=0.15", fc="w", ec="none", alpha=0.8)
    for k, s in enumerate(sources, 1):
        color = INSIDE if s["place"] == "inside" else BESIDE
        if s["place"] == "direction":
            to = np.array([np.sin(np.radians(s["azimuth_deg"])), np.cos(np.radians(s["azimuth_deg"]))]) * axis[-1]
            ax.annotate("", 0.97 * to, 0.62 * to, arrowprops=dict(arrowstyle="-|>", color=color, lw=2))
            at = 0.55 * to
        else:
            for c, extra in (("w", 2.4), (color, 0)):
                ax.contour(axis, axis, g["spot%d" % k][:], levels=[0.5], colors=c, linewidths=1.3 + extra)
            at = np.array([s["x_km"], s["y_km"]])
            ax.plot(*at, "x", color="w", ms=5, mew=1.4)
        ax.annotate(
            str(s["source"]), at, (9, 9), textcoords="offset points", color=color, fontsize=13, weight="bold", bbox=halo
        )
    ax.set_aspect("equal")
    ax.set_xlim(axis[0], axis[-1])
    ax.set_ylim(axis[0], axis[-1])
    ax.set_xlabel("East (km)")
    ax.set_ylabel("North (km)")
    note = "\u00d7 source or scatterer" if len(sources) else "no local source above the limit"
    ax.text(0.03, 0.97, note, transform=ax.transAxes, va="top", fontsize=12, bbox=halo)
    fig.colorbar(
        image, ax=ax, location="bottom", shrink=0.85, aspect=28, pad=0.02, label="Fit $B$ of a source at the point"
    )


def _azimuths(ax, g, row):
    ax.plot(g["azimuth_deg"][:], g["b_plane"][:], color=style.BLUE, lw=1.3)
    for name, color, y in (("inside", INSIDE, 0), ("beside", BESIDE, 1)):
        ax.axhline(row["b_" + name], color=color, lw=1.4)
        ax.text(
            0.98,
            0.96 - 0.13 * y,
            "%s / rivals %.2f (limit %.2f)" % (name, row["ratio_" + name], row["limit_" + name]),
            transform=ax.transAxes, ha="right", va="top", color=color, fontsize=11.5,
        )  # fmt: skip
    ax.set_xlim(0, 360)
    ax.set_xticks(range(0, 361, 90))
    ax.set_ylim(min(0, g["b_plane"][:].min()), 1.5 * max(row["b_inside"], row["b_beside"], row["b_plane"]))
    ax.set_xlabel("Azimuth plane waves come from (\u00b0)")
    ax.set_ylabel("Fit $B$")
