"""The figure of the local source example: where swant sources puts the source, and the errors of the phase velocities
without and with it.

    python plot.py CONFIG_QUICK CONFIG OUT.png EAST NORTH SHARE       the last three: the true source
"""

import csv
import os
import sys

import h5py
import matplotlib.pyplot as plt
import numpy as np

from swant import api
from swant.plotting.style import ENERGY

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402
import truth  # noqa: E402

quick, config, figure = sys.argv[1:4]
east, north, share = (float(v) for v in sys.argv[4:])
cfg = api.load_config(config)
folder = os.path.join(cfg["output_dir"], "5_sources", "data")
with open(os.path.join(folder, "sources.csv")) as fh:
    sources = list(csv.DictReader(fh))
fig = plt.figure(figsize=(8.2, 3.7))
grid = fig.add_gridspec(1, 2, left=0.07, right=0.98, top=0.9, bottom=0.14, wspace=0.3, width_ratios=[1.15, 1])

ax = fig.add_subplot(grid[0])
with h5py.File(os.path.join(folder, "maps.h5"), "r") as h:
    band = h[sorted(k for k in h if isinstance(h[k], h5py.Group))[0]]
    axis, b = band["axis_km"][:], band["b"][:]  # [y, x], km from the middle of the array
    middle = arrays.to_xy(*h["middle_lon_lat"][:].reshape(2, 1))[0]
im = ax.pcolormesh(middle[0] + axis, middle[1] + axis, b, cmap=ENERGY, vmin=0, shading="gouraud", rasterized=True)
fig.colorbar(im, ax=ax, pad=0.02).set_label("Fit of a source at the point")
ax.plot(*arrays.stations("quick")[0].T, "^", ms=4, mfc="none", mec="k", mew=0.6)
ax.plot(east, north, "o", ms=11, mfc="none", mec="k", mew=1.4, label="true source")
for s in sources:
    if s["lon"]:  # empty when only the direction is known
        px, py = arrays.to_xy(np.array([float(s["lon"])]), np.array([float(s["lat"])]))[0]
        ax.plot(px, py, "x", ms=7, mew=1.8, color="k", label="found")
        print("found %.2f km east, %.2f km north, %.2f km from the true place; ratio %s, limit %s"
              % (px, py, np.hypot(px - east, py - north), s["ratio"], s["limit"]))  # fmt: skip
        print("paths disturbed: %s of %s" % (s["paths_affected"], s["paths"]))
ax.set(
    aspect="equal",
    xlim=(-7, 7),
    ylim=(-7, 7),
    xticks=range(-6, 7, 3),
    yticks=range(-6, 7, 3),
    xlabel="East (km)",
    ylabel="North (km)",
)
ax.legend(framealpha=0.85, edgecolor="none", loc="lower left")
panels.title(
    ax, "a", "search for the source, %s–%s Hz" % tuple("%.2g" % float(sources[0][k]) for k in ("fmin_hz", "fmax_hz"))
)

ax = fig.add_subplot(grid[1])
for path, name, color in ((quick, "without the source", "0.4"), (config, "with the source", "C3")):
    table, error, _ = truth.errors(api.load_config(path))
    f = np.unique(table["frequency_hz"])
    f = f[[np.sum(table["frequency_hz"] == v) >= 30 for v in f]]
    q = np.array([np.percentile(error[table["frequency_hz"] == v], [5, 50, 95]) for v in f]).T
    ax.fill_between(f, q[0], q[2], color=color, alpha=0.3, lw=0)
    ax.plot(f, q[1], color=color, lw=1.6, label=name)
    print("%s: %d phase velocities, median |error| %.2f %%, 95 %% below %.1f %%"
          % (name, len(error), *np.percentile(np.abs(error), [50, 95])))  # fmt: skip
ax.axhline(0, color="k", lw=0.7)
panels.log_ticks(ax, 0.45, 3)
ax.set(xlabel="Frequency (Hz)", ylabel="Error of c (%)")
ax.legend(frameon=False, loc="upper left", title="median and 5–95 %", title_fontsize=8.5)
panels.title(ax, "b", "phase velocities of all pairs")
fig.savefig(figure)
print("figure: %s" % figure)
