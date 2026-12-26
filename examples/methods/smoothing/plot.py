"""The figure of the smoothing example: the L-curve, the models with three weights against the true one, and the 3 km
checkerboard with the travel times of rays and of waves.

    python plot.py CONFIG CONFIG_LIGHT CONFIG_HEAVY OUT.png        and OUT_maps.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api
from swant.plotting.style import BLUE, GREY, INK, RED, colorbar, km_axes, sheet, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

DEPTH = 0.4  # km, of the slices
config, light, heavy, figure = sys.argv[1:]
cfgs = [api.load_config(p) for p in (light, config, heavy)]
out = cfgs[1]["output_dir"]
stations = arrays.stations("quick")[0]


def table(*path):
    return np.genfromtxt(os.path.join(out, *path), delimiter=",", names=True)


fig, axs, _ = sheet(1, 3, 1.15, gap=0.6)
ax = axs[0, 0]
curve = table("5_lcurve", "data", "lcurve.csv")
x, y = 100 * curve["rms_relative_residual"], 100 * curve["rms_relative_roughness"]
ax.loglog(x, y, "o-", color=INK, ms=4, lw=1)
for w, a, b in zip(curve["weight"], x, y):
    ax.annotate("%g" % w, (a, b), (6, 4), textcoords="offset points", fontsize=8.5)
ax.set(
    xlabel="Residual (%)",
    ylabel="Roughness (%)",
    xlim=(0.9 * x.min(), 1.4 * x.max()),
    ylim=(0.8 * y.min(), 1.4 * y.max()),
)
ax.set_xticks([0.5, 1, 2])
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(plt.FormatStrFormatter("%g"))
    axis.set_minor_formatter(plt.NullFormatter())
title(ax, "a", "L-curve")

ax = axs[0, 1]
fine = np.linspace(-8.5, 8.5, 341)
cells = [("True", fine, fine, panels.true_percent(*np.meshgrid(fine, fine, indexing="ij"), DEPTH))]
for cfg, color in zip(cfgs, (RED, INK, BLUE)):
    a, b, depth, found, rows = panels.recovery(cfg)
    weight = cfg["inv"]["weight"]
    ax.plot(rows[:, 1], rows[:, 0], "o-", color=color, ms=4, label="%g" % weight)
    cells.append(("Weight %g" % weight, a, b, found[:, :, int(np.argmin(np.abs(depth - DEPTH)))]))
    print("weight %g; depth_km, correlation, slope" % weight)
    print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
ax.set(xlim=(0, 1), ylim=(1.6, -0.05), xlabel="Correlation", ylabel="Depth (km)")
ax.set_yticks([0, 0.5, 1, 1.5])
ax.legend(loc="lower left", title="weight")
title(ax, "b", "Models and truth")

ax = axs[0, 2]
print("3 km checkerboard; depth_km, correlation and slope with rays, with waves")
rays, waves = (table(folder, "data", "recovery.csv") for folder in ("5_checker_3km", "5_checker_3km_waves"))
for t, style, color, name in ((rays, "o-", INK, "rays"), (waves, "s--", RED, "waves")):
    ax.plot(t["slope"], t["depth_km"], style, color=color, ms=4, label=name)
ax.set(xlim=(-0.35, 1.05), ylim=(2.1, -0.05), xlabel="Recovered (1: fully)", ylabel="Depth (km)")
ax.axvline(0, color=GREY, lw=0.8)
ax.legend(loc="center left", title="travel times", frameon=True, framealpha=1, edgecolor="none")
title(ax, "c", "3 km checkerboard")
for row in zip(rays["depth_km"], rays["correlation"], rays["slope"], waves["correlation"], waves["slope"]):
    print("  %4.1f   %5.2f %5.2f   %5.2f %5.2f" % row)

panels.save(fig, figure)
fig, axs, bar = sheet(1, 4, foot=True)
for column, (name, a, b, v) in enumerate(cells):
    ax = axs[0, column]
    im = panels.slice_map(ax, a, b, v, 30, stations)
    title(ax, "abcd"[column], name)
    km_axes(ax, True, column == 0)
    if column:
        panels.outline(ax, lambda x, y: panels.true_percent(x, y, DEPTH))
colorbar(im, bar, "Change of Vs at %g km (%%)" % DEPTH)
panels.save(fig, figure, "maps")
