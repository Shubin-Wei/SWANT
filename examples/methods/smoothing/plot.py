"""The figure of the smoothing example: the L-curve, the models with three weights against the true one, and the 3 km
checkerboard with the travel times of rays and of waves.

    python plot.py CONFIG CONFIG_LIGHT CONFIG_HEAVY OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

DEPTH = 0.4  # km, of the slices
config, light, heavy, figure = sys.argv[1:]
cfgs = [api.load_config(p) for p in (light, config, heavy)]
out = cfgs[1]["output_dir"]
stations = arrays.stations("quick")[0]
fig = plt.figure(figsize=(8.4, 6.2))
top = fig.add_gridspec(1, 3, left=0.08, right=0.97, top=0.95, bottom=0.6, wspace=0.34)
low = fig.add_gridspec(1, 5, left=0.08, right=0.92, top=0.46, bottom=0.08, width_ratios=[1, 1, 1, 1, 0.06])


def table(*path):
    return np.genfromtxt(os.path.join(out, *path), delimiter=",", names=True)


ax = fig.add_subplot(top[0])
curve = table("5_lcurve", "data", "lcurve.csv")
x, y = 100 * curve["rms_relative_residual"], 100 * curve["rms_relative_roughness"]
ax.loglog(x, y, "o-", color="k", ms=5, lw=1)
for w, a, b in zip(curve["weight"], x, y):
    ax.annotate("%g" % w, (a, b), (6, 4), textcoords="offset points", fontsize=9)
ax.set(
    xlabel="Residual (%)",
    ylabel="Roughness (%)",
    xlim=(0.9 * x.min(), 1.25 * x.max()),
    ylim=(0.8 * y.min(), 1.4 * y.max()),
)
ax.set_xticks([0.5, 1, 2])
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(plt.FormatStrFormatter("%g"))
    axis.set_minor_formatter(plt.NullFormatter())
panels.title(ax, "a", "L-curve")

ax = fig.add_subplot(top[1])
fine = np.linspace(-6, 6, 241)
cells = [("true", fine, fine, panels.true_percent(*np.meshgrid(fine, fine, indexing="ij"), DEPTH))]
for cfg, color in zip(cfgs, ("C1", "k", "C0")):
    a, b, depth, found, rows = panels.recovery(cfg)
    weight = cfg["inv"]["weight"]
    ax.plot(rows[:, 1], rows[:, 0], "o-", color=color, ms=4, label="%g" % weight)
    cells.append(("weight %g" % weight, a, b, found[:, :, int(np.argmin(np.abs(depth - DEPTH)))]))
    print("weight %g; depth_km, correlation, slope" % weight)
    print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
ax.set(xlim=(0, 1), ylim=(1.6, -0.05), xlabel="Correlation with the true dVs", ylabel="Depth (km)")
ax.legend(frameon=False, loc="lower left", title="weight", title_fontsize=8.5)
panels.title(ax, "b", "models against the truth")

ax = fig.add_subplot(top[2])
print("3 km checkerboard; depth_km, correlation and slope with rays, with waves")
rays, waves = (table(folder, "data", "recovery.csv") for folder in ("5_checker_3km", "5_checker_3km_waves"))
for t, style, name in ((rays, "ko-", "rays"), (waves, "C3s--", "waves")):
    ax.plot(t["slope"], t["depth_km"], style, ms=4, label=name)
ax.set(xlim=(-0.35, 1.05), ylim=(2.1, -0.05), xlabel="Slope (1: fully recovered)", ylabel="Depth (km)")
ax.axvline(0, color="0.7", lw=0.8)
ax.legend(frameon=False, loc="center left", title="travel times of", title_fontsize=8.5)
panels.title(ax, "c", "3 km checkerboard")
for row in zip(rays["depth_km"], rays["correlation"], rays["slope"], waves["correlation"], waves["slope"]):
    print("  %4.1f   %5.2f %5.2f   %5.2f %5.2f" % row)

for column, (name, a, b, v) in enumerate(cells):
    ax = fig.add_subplot(low[column])
    im = panels.slice_map(ax, a, b, v, 30, stations)
    panels.title(ax, "defg"[column], "%s, %g km" % (name, DEPTH))
    ax.tick_params(labelleft=column == 0)
    ax.set(xlabel="East (km)", ylabel="" if column else "North (km)")
fig.colorbar(im, cax=fig.add_subplot(low[4]), extend="both").set_label("dVs (%)")
fig.savefig(figure)
print("figure: %s" % figure)
