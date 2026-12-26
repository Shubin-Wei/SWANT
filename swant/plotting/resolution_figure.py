"""Figure of swant resolution (5_resolution/figures/resolution.png), from the files in its data/; with --errors
errors_figure draws a second one.  The panels are lettered in this order; up to three depths, fewer where the model has few:

maps      the averaging kernels of these depths at the node nearest the centre of the array (cross), summed over depth;
          circle: its diameter is the horizontal resolution; dot: the centre of the kernel; triangles: stations; dashed:
          the section below
sections  the same kernels in the vertical section along the array, what each depth layer contributes; a map and a section
          of each kernel as in Zaroli (2019, Fig. 6), each relative to its maximum, with the contour of one half
matrix    what each depth layer contributes to the model value at each depth, the node itself framed
curves    the horizontal resolution and the distance of the kernel's centre from the node, median and 16-84 % range of
          the nodes under the array
"""

import os
from string import ascii_lowercase

import h5py
import numpy as np
from scipy.ndimage import map_coordinates

from .. import geo
from ..inversion.resolution import horizontal_centre
from . import errors_figure, style
from .inv_figures import inversion_stations
from .style import plt

MARK = style.RED  # the node


def make(cfg, step):
    stations = inversion_stations(cfg)
    with step.figure("resolution"):
        draw(step.path(), stations, step.fig("resolution"), int(cfg["plots"]["dpi"]))
    errors_figure.make(cfg, step, stations)


def draw(data, stations, out, dpi):
    table = np.loadtxt(os.path.join(data, "resolution.csv"), delimiter=",", skiprows=1, ndmin=2)
    layers = np.loadtxt(os.path.join(data, "depth_kernels.csv"), delimiter=",", skiprows=1, ndmin=2)[:, 1:]
    with h5py.File(os.path.join(data, "centre_kernels.h5"), "r") as h:
        lon, lat, depths = (h[k][()] for k in ("lon", "lat", "depth_km"))
        kernels, node = h["kernels"][()], h["node_lon_lat"][()]
    style.apply(12)
    fig = plt.figure(figsize=(10.8, 12.6), layout="constrained")
    top, bottom = fig.subfigures(2, 1, height_ratios=(1.15, 1), hspace=0.02)
    shown = _kernels(top, kernels, lon, lat, depths, node, stations, table)
    _summary(bottom, table, layers, depths, ascii_lowercase[2 * shown :])
    style.save(fig, out, dpi)


def _kernels(fig, kernels, lon, lat, depths, node, stations, table):
    """kernels [node depth, depth, lon, lat]; the depth nodes are evenly spaced, as in _summary.  -> the number
    of depths drawn."""
    n = len(depths)
    targets = np.unique(np.round(np.array([0.17, 0.5, 0.83]) * (n - 1)).astype(int))
    kx, ky = geo.km_per_degree(float(node[1]))
    sta = np.array([((s["lon"] - node[0]) * kx, (s["lat"] - node[1]) * ky) for s in stations.values()])
    along = np.linalg.svd(sta - sta.mean(axis=0), full_matrices=False)[2][0]  # the long axis of the array
    along = along * (1 if along[np.argmax(np.abs(along))] > 0 else -1)
    here = np.isclose(table[:, 0], node[0], atol=1e-5) & np.isclose(table[:, 1], node[1], atol=1e-5)
    widths = [float(table[here & np.isclose(table[:, 2], depths[k], atol=1e-4), 4][0]) for k in targets]
    half = 1.6 * np.nanmax(widths)
    fine = np.linspace(-half, half, 241)
    deep = np.linspace(0, n - 1, 241)
    step = (lon[1] - lon[0]) * kx, (lat[1] - lat[0]) * ky
    at = [np.argmin(np.abs(v - c)) for v, c in ((lon, node[0]), (lat, node[1]))]
    xy = np.c_[np.repeat((lon - node[0]) * kx, len(lat)), np.tile((lat - node[1]) * ky, len(lon))]
    axes = fig.subplots(2, len(targets), sharex=True, sharey="row", height_ratios=(1.25, 1))
    for k, width, (ax, bx), a, b in zip(targets, widths, axes.T, ascii_lowercase, ascii_lowercase[len(targets) :]):
        across = map_coordinates(
            kernels[k].sum(axis=0), np.broadcast_arrays(at[0] + fine / step[0], at[1] + fine[:, None] / step[1])
        )
        u, v = (at[i] + fine * along[i] / step[i] for i in (0, 1))
        section = map_coordinates(kernels[k], np.broadcast_arrays(deep[:, None], u, v), mode="nearest")
        for q, v, z in ((ax, across, fine), (bx, section, deep)):
            image = q.pcolormesh(
                fine, z, v / v.max(), cmap=style.CHANGE, vmin=-1, vmax=1, shading="gouraud", rasterized=True
            )
            q.contour(fine, z, v / v.max(), levels=[0.5], colors="0.2", linewidths=0.8)
        inside = (np.abs(sta) < half).all(axis=1)
        ax.plot(*sta[inside].T, "^", color="0.35", ms=3.5, mec="none", alpha=0.7)
        ax.plot(fine * along[0], fine * along[1], "--", color="0.35", lw=0.8)
        if np.isfinite(width):
            ax.add_patch(plt.Circle((0, 0), width / 2, fill=False, ec=MARK, lw=1.4))
        for q, z in ((ax, 0), (bx, k)):
            q.plot(0, z, "+", color=MARK, ms=9, mew=1.6)
        ax.plot(*horizontal_centre(kernels[k].sum(axis=0).ravel(), xy), "o", color=MARK, ms=5, mec="w", mew=0.8)
        ax.set_box_aspect(1)
        bx.set_box_aspect(0.8)
        ax.set_xlim(-half, half)
        ax.set_ylim(-half, half)
        ax.set_title("(%s) Node at %g km" % (a, depths[k]), loc="left", fontsize=13)
        bx.set_title("(%s)" % b, loc="left", fontsize=13)
        bx.set_ylim(n - 1, 0)
        ax.tick_params(labelbottom=True)
        ax.set_xlabel("East (km)")
        bx.set_xlabel("Along the dashed line (km)")
    axes[0, 0].set_ylabel("North (km)")
    axes[1, 0].set_ylabel("Depth (km)")
    axes[1, 0].set_yticks(np.arange(n), ["%g" % z for z in depths], fontsize=9.5)
    fig.colorbar(image, ax=axes, shrink=0.55, aspect=28, pad=0.015, label="Averaging kernel relative to its maximum")
    marks = (
        ("Node", dict(marker="+", ls="", color=MARK, ms=9, mew=1.6)),
        ("Centre of the kernel", dict(marker="o", ls="", color=MARK, ms=6, mec="w")),
        ("Resolution (diameter)", dict(marker="o", ls="", mfc="none", mec=MARK, ms=11, mew=1.4)),
        ("Half of the maximum", dict(color="0.2", lw=0.8)),
        ("Section", dict(color="0.35", lw=0.8, ls="--")),
        ("Station", dict(marker="^", ls="", color="0.35", ms=5, mec="none")),
    )
    fig.legend([plt.Line2D([], [], **look) for _, look in marks], [name for name, _ in marks],
               loc="outside lower center", borderaxespad=0, borderpad=0.9, ncols=len(marks), fontsize=10.5,
               columnspacing=1.3, handletextpad=0.4, handlelength=1.6)  # fmt: skip
    return len(targets)


def _summary(fig, table, layers, depths, letters):
    """The depth nodes are evenly spaced, so that the thin shallow layers can be read."""
    n = len(depths)
    rows, names = np.arange(n), ["%g" % z for z in depths]
    ax, bx = fig.subplots(1, 2, width_ratios=(2.5, 1))
    percent = 100 * layers
    top = max(20, 10 * np.ceil(percent.max() / 10))
    image = ax.imshow(percent, cmap=style.CHANGE, vmin=-top, vmax=top, aspect="auto")
    for i, j in np.argwhere(np.abs(percent) >= 5):
        text = ("%.0f" % percent[i, j]).replace("-", "\u2212")
        ax.text(
            j, i, text, ha="center", va="center", fontsize=9.5, color="w" if abs(percent[i, j]) > 0.55 * top else "0.2"
        )
    for k in rows:
        ax.add_patch(plt.Rectangle((k - 0.5, k - 0.5), 1, 1, fill=False, ec="0.15", lw=1.0))
    ax.set_xticks(rows, names)
    ax.set_yticks(rows, names)
    ax.tick_params(length=0)
    ax.set_xlabel("True structure at depth (km)")
    ax.set_ylabel("Model value at depth (km)")
    ax.set_title("(%s) Contribution of each depth to the model value" % letters[0], loc="left", fontsize=13)
    bar = fig.colorbar(image, ax=ax, pad=0.015, aspect=28, label="Contribution (%; within ±5 % not numbered)")
    bar.ax.set_ylim(min(0, 10 * np.floor(percent.min() / 10)), top)

    at = [np.isclose(table[:, 2], z, atol=1e-4) for z in depths]
    for column, color, label in ((4, style.BLUE, "Resolution"), (5, MARK, "Centre to node")):
        low, mid, high = np.array([np.nanpercentile(table[m, column], (16, 50, 84)) for m in at]).T
        bx.fill_betweenx(rows, low, high, color=color, alpha=0.2, lw=0)
        bx.plot(mid, rows, "o-", color=color, ms=5.5, lw=1.4, mec="w", mew=0.7, label=label)
    bx.set_xlim(0, 1.08 * np.nanmax([np.nanpercentile(table[m, 4:6], 84, axis=0) for m in at]))
    bx.legend(loc="lower right", bbox_to_anchor=(1.02, 1), ncols=2, columnspacing=1, handlelength=1.5, fontsize=10)
    bx.set_ylim(n - 0.5, -0.5)
    bx.set_yticks(rows, names)
    bx.tick_params(axis="y", length=0)
    bx.set_xlabel("Horizontal distance (km)")
    bx.set_ylabel("Depth (km)")
    bx.set_title("(%s)" % letters[1], loc="left", fontsize=13, pad=26)  # above the legend
