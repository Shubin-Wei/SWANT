"""The figure of the group velocity example: the models from phase velocities, group velocities and both against the
true one.

    python plot.py CONFIG_PHASE CONFIG_GROUP CONFIG_BOTH OUT.png        and OUT_maps.png
"""

import os
import sys

import numpy as np

from swant import api
from swant.plotting.style import SERIES, colorbar, km_axes, sheet, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

DEPTHS = 0.0, 0.4  # km, nodes of the model
NAMES = "phase", "group", "both"
stations = arrays.stations("quick")[0]
fig, axs, _ = sheet(1, 2, 0.85, gap=0.72)
fine = np.linspace(-8.5, 8.5, 341)
true = [panels.true_percent(*np.meshgrid(fine, fine, indexing="ij"), z) for z in DEPTHS]
cells = [[(fine, fine, t) for t in true]]
for name, path, color in zip(NAMES, sys.argv[1:4], SERIES):
    cfg = api.load_config(path)
    x, y, depth, found, rows = panels.recovery(cfg)
    residual = np.genfromtxt(os.path.join(cfg["output_dir"], "4_inv", "data", "residuals.csv"), delimiter=",", names=True,
                             dtype=None, encoding="utf-8")  # fmt: skip
    print("%s: %d travel times; depth_km, correlation, slope" % (name, residual["travel_times"].sum()))
    print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
    for ax, column in zip(axs[0], (1, 2)):
        ax.plot(rows[:, column], rows[:, 0], "o-", color=color, ms=4, label=name)
    cells.append([(x, y, found[:, :, int(np.argmin(np.abs(depth - z)))]) for z in DEPTHS])
for ax, letter, text in zip(axs[0], "ab", ("Correlation with the true change of Vs", "Share of its amplitude")):
    ax.set(xlim=(0, 1.05), ylim=(1.6, -0.05), xlabel="Recovered (1: fully)", ylabel="Depth (km)")
    title(ax, letter, text)
axs[0, 1].legend(loc="lower right", title="travel times of")
panels.save(fig, sys.argv[4])
fig, axs, bar = sheet(2, 4, foot=True)
for column, (name, fields) in enumerate(zip(("True", *(n.capitalize() for n in NAMES)), cells)):
    for r, (x, y, v) in enumerate(fields):
        ax = axs[r, column]
        im = panels.slice_map(ax, x, y, v, 30, stations)
        title(ax, "abcdefgh"[4 * r + column], "%s, %g km" % (name, DEPTHS[r]))
        km_axes(ax, r == 1, column == 0)
        if column:
            panels.outline(ax, lambda x, y, z=DEPTHS[r]: panels.true_percent(x, y, z))
colorbar(im, bar, "Change of Vs (%)")
panels.save(fig, sys.argv[4], "maps")
