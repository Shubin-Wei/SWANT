"""The figure of the Love-wave example: measured against true phase velocities, true and recovered Vsh, and how much
is recovered at each depth.

    python plot.py CONFIG OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import make_ccfs  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTHS = 0.2, 0.4, 1.0  # km, nodes of the model
config, figure = sys.argv[1:]
cfg = api.load_config(config)
stations, names = arrays.stations("quick")
fig = plt.figure(figsize=(7.5, 8.2))
top = fig.add_gridspec(1, 2, left=0.09, right=0.97, top=0.96, bottom=0.65, wspace=0.42)
grid = fig.add_gridspec(2, 4, left=0.09, right=0.92, top=0.55, bottom=0.06, width_ratios=[1, 1, 1, 0.06], hspace=0.16)

# (a) every measured phase velocity against the true one, the average along the path
table = api.read_dispersion(cfg)
table = table[np.isfinite(table["c_kms"])]
at = {"SY." + name: p for name, p in zip(names, stations)}
a, b = (np.array([at[s] for s in table[k]]) for k in ("sta1", "sta2"))
maps = make_ccfs.love_maps(anisotropic=False)
time, _, distance = make_ccfs.path_times(a, b, maps, 0)
f = table["frequency_hz"]
c = np.array([np.interp(np.log(q), np.log(maps["freqs"]), d / t) for q, d, t in zip(f, distance, time)])
ax = fig.add_subplot(top[0])
im = ax.scatter(c, table["c_kms"], s=3, c=np.log2(f), cmap="viridis", rasterized=True)
ax.plot([0.9, 2.6], [0.9, 2.6], "k", lw=0.8)
ax.set(xlim=(0.9, 2.6), ylim=(0.9, 2.6), aspect="equal", xlabel="True c (km/s)", ylabel="Measured c (km/s)")
ticks = [0.5, 1, 2]
fig.colorbar(im, ax=ax, ticks=np.log2(ticks), fraction=0.045, pad=0.03, label="Frequency (Hz)").ax.set_yticklabels(
    ticks
)
panels.title(ax, "a", "Love waves, all pairs")
error = 100 * np.abs(table["c_kms"] / c - 1)
print("phase velocities: %d, |error| median %.2f %%, 95 %% below %.2f %%" % (c.size, *np.percentile(error, [50, 95])))

# (c-h) true and recovered Vsh, in percent of the velocity outside the structures
lon, lat, depth, values = api.read_model(cfg)  # with Love waves vs_kms is Vsh
x, y = panels.grid_km(lon, lat)
found = panels.percent(values["vs_kms"], x, y, depth, values["dws"] > 0)


def true(x, y, z):
    return 100 * model3d.anomaly(x, y, z)


panels.true_and_found(fig, grid, "cdefgh", (x, y, depth), true, found, DEPTHS, 30, stations, "dVsh (%)")

# (b) correlation and slope at each depth (Vsh of the last nodes: no structures there)
at = np.meshgrid(x, y, indexing="ij")
rows = [(z, *panels.fit(true(*at, z), found[:, :, k], values["dws"][:, :, k] > 0)) for k, z in enumerate(depth[:-1])]
rows = np.array([r for r in rows if np.isfinite(r[1])])
ax = fig.add_subplot(top[1])
ax.plot(rows[:, 1], rows[:, 0], "ko-", ms=4, label="correlation with the true dVsh")
ax.plot(rows[:, 2], rows[:, 0], "s--", ms=4, color="C3", label="slope: share of its amplitude")
ax.set(xlim=(0, 1), ylim=(1.9, -0.05), ylabel="Depth (km)", xlabel="1: fully recovered")
ax.legend(frameon=False, loc="lower center")
panels.title(ax, "b", "recovery at each depth")
fig.savefig(figure)
print("depth_km, correlation, slope")
print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
print("figure: %s" % figure)
