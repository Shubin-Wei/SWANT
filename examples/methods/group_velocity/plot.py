"""The figure of the group velocity example: the models from phase velocities, group velocities and both against the
true one.

    python plot.py CONFIG_PHASE CONFIG_GROUP CONFIG_BOTH OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

DEPTHS = 0.0, 0.4  # km, nodes of the model
NAMES, COLORS = ("phase", "group", "both"), ("k", "C1", "C0")
stations = arrays.stations("quick")[0]
fig = plt.figure(figsize=(8.4, 7.4))
top = fig.add_gridspec(1, 2, left=0.08, right=0.97, top=0.96, bottom=0.66, wspace=0.25)
low = fig.add_gridspec(2, 5, left=0.08, right=0.92, top=0.57, bottom=0.07, width_ratios=[1, 1, 1, 1, 0.06], hspace=0.14)
axs = [fig.add_subplot(top[k]) for k in range(2)]
fine = np.linspace(-6, 6, 241)
true = [panels.true_percent(*np.meshgrid(fine, fine, indexing="ij"), z) for z in DEPTHS]
cells = [[(fine, fine, t) for t in true]]
for name, path, color in zip(NAMES, sys.argv[1:4], COLORS):
    cfg = api.load_config(path)
    x, y, depth, found, rows = panels.recovery(cfg)
    residual = np.genfromtxt(os.path.join(cfg["output_dir"], "4_inv", "data", "residuals.csv"), delimiter=",", names=True,
                             dtype=None, encoding="utf-8")  # fmt: skip
    print("%s: %d travel times; depth_km, correlation, slope" % (name, residual["travel_times"].sum()))
    print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
    for ax, column in zip(axs, (1, 2)):
        ax.plot(rows[:, column], rows[:, 0], "o-", color=color, ms=4, label=name)
    cells.append([(x, y, found[:, :, int(np.argmin(np.abs(depth - z)))]) for z in DEPTHS])
for ax, letter, text in zip(axs, "ab", ("correlation with the true dVs", "slope: share of its amplitude")):
    ax.set(xlim=(0, 1.05), ylim=(1.6, -0.05), xlabel="1: fully recovered", ylabel="Depth (km)")
    panels.title(ax, letter, text)
axs[1].legend(frameon=False, loc="lower right", title="travel times of", title_fontsize=8.5)
for column, (name, fields) in enumerate(zip(("true", *NAMES), cells)):
    for r, (x, y, v) in enumerate(fields):
        ax = fig.add_subplot(low[r, column])
        im = panels.slice_map(ax, x, y, v, 30, stations)
        panels.title(ax, "cdefghij"[4 * r + column], "%s, %g km" % (name, DEPTHS[r]))
        ax.tick_params(labelbottom=r == 1, labelleft=column == 0)
        ax.set(xlabel="East (km)" if r else "", ylabel="" if column else "North (km)")
fig.colorbar(im, cax=fig.add_subplot(low[:, 4]), extend="both").set_label("dVs (%)")
fig.savefig(sys.argv[4])
print("figure: %s" % sys.argv[4])
