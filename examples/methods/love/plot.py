"""The figure of the Love-wave example: measured against true phase velocities, true and recovered Vsh, and how much
is recovered at each depth.

    python plot.py CONFIG OUT.png        and OUT_maps.png
"""

import os
import sys

import numpy as np

from swant import api
from swant.plotting.style import BLUE, INK, RED, sheet, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import make_ccfs  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTHS = 0.2, 0.4, 1.0  # km, nodes of the model
config, figure = sys.argv[1:]
cfg = api.load_config(config)
stations, names = arrays.stations("quick")
fig, axs, _ = sheet(1, 2, 0.85, gap=0.72)

# (a) every measured phase velocity against the true one, the average along the path
table = api.read_dispersion(cfg)
table = table[np.isfinite(table["c_kms"])]
at = {"SY." + name: p for name, p in zip(names, stations)}
a, b = (np.array([at[s] for s in table[k]]) for k in ("sta1", "sta2"))
fields = make_ccfs.love_maps(anisotropic=False)
time, _, distance = make_ccfs.path_times(a, b, fields, 0)
f = table["frequency_hz"]
c = np.array([np.interp(np.log(q), np.log(fields["freqs"]), d / t) for q, d, t in zip(f, distance, time)])
ax = axs[0, 0]
ax.plot(c, table["c_kms"], ".", color=BLUE, ms=2.5, mew=0, alpha=0.35, rasterized=True)
ax.plot([0.9, 2.6], [0.9, 2.6], color=INK, lw=0.8)
ax.set(xlim=(0.9, 2.6), ylim=(0.9, 2.6), xlabel="True c (km/s)", ylabel="Measured c (km/s)")
title(ax, "a", "Phase velocities, all pairs")
error = 100 * np.abs(table["c_kms"] / c - 1)
print("phase velocities: %d, |error| median %.2f %%, 95 %% below %.2f %%" % (c.size, *np.percentile(error, [50, 95])))

# the maps: true and recovered Vsh, in percent of the velocity outside the structures
lon, lat, depth, values = api.read_model(cfg)  # with Love waves vs_kms is Vsh
x, y = panels.grid_km(lon, lat)
found = panels.percent(values["vs_kms"], x, y, depth, values["dws"] > 0)


def true(x, y, z):
    return 100 * model3d.anomaly(x, y, z)


maps = panels.true_and_found((x, y, depth), true, found, DEPTHS, 30, stations, "Change of Vsh (%)")

# (b) correlation and slope at each depth (Vsh of the last nodes: no structures there)
at = np.meshgrid(x, y, indexing="ij")
rows = [(z, *panels.fit(true(*at, z), found[:, :, k], values["dws"][:, :, k] > 0)) for k, z in enumerate(depth[:-1])]
rows = np.array([r for r in rows if np.isfinite(r[1])])
ax = axs[0, 1]
ax.plot(rows[:, 1], rows[:, 0], "o-", color=INK, ms=4, label="correlation")
ax.plot(rows[:, 2], rows[:, 0], "s--", ms=4, color=RED, label="share of the amplitude")
ax.set(xlim=(0, 1), ylim=(2.3, -0.05), ylabel="Depth (km)", xlabel="Recovered (1: fully)")
ax.legend(loc="lower center")
title(ax, "b", "Vsh against the truth")
print("depth_km, correlation, slope")
print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
panels.save(fig, figure)
panels.save(maps, figure, "maps")
