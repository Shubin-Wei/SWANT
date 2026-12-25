"""The figure of the joint example: true and recovered Vsh/Vsv, its depth profile in the two anisotropic areas, and the
fit of both waves with one Vs and with two velocities.

    python plot.py CONFIG_RAYLEIGH OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTHS = 0.2, 0.5, 1.5  # km, nodes of the model
config, figure = sys.argv[1:]
cfg = api.load_config(config)
stations = arrays.stations("quick")[0]
lon, lat, depth, values = api.read_model(cfg, joint=True)
x, y = panels.grid_km(lon, lat)
found = values["vsh_vsv"]
both = np.minimum(values["dws_rayleigh"], values["dws_love"]) > 0
at = np.meshgrid(x, y, indexing="ij")

fig = plt.figure(figsize=(7.5, 8.2))
top = fig.add_gridspec(1, 2, left=0.09, right=0.97, top=0.96, bottom=0.65, wspace=0.28)
grid = fig.add_gridspec(2, 4, left=0.09, right=0.92, top=0.55, bottom=0.06, width_ratios=[1, 1, 1, 0.06], hspace=0.16)

# (a) the misfit of each wave alone, with one Vs for both, and with Vsv and Vsh/Vsv
fit = np.genfromtxt(os.path.join(cfg["output_dir"], "5_joint", "data", "fit.csv"), delimiter=",", names=True, dtype=None,
                    encoding="utf-8")  # fmt: skip
total = fit[fit["period_s"].astype(str) == "all"]
ax = fig.add_subplot(top[0])
columns = (
    ("rms_alone", "each wave alone", "0.75"),
    ("rms_one_vs", "one Vs", "C3"),
    ("rms_anisotropic", "Vsv, Vsh/Vsv", "C0"),
)
for k, (name, label, color) in enumerate(columns):
    bars = ax.bar(np.arange(2) + 0.27 * (k - 1), total[name], 0.25, color=color, label=label)
    ax.bar_label(bars, fmt="%.1f", fontsize=8.5)
ax.set_xticks([0, 1], [w.capitalize() for w in total["wave"]])
ax.set(ylabel="Relative rms misfit (%)", ylim=(0, 1.35 * total["rms_one_vs"].max()))
ax.legend(frameon=False, loc="upper left")
panels.title(ax, "a", "fit of the travel times")

# (b) Vsh/Vsv in the two areas and outside them against depth, medians
ax = fig.add_subplot(top[1])
print("Vsh/Vsv, medians: depth_km; true and recovered in the area above 1, in the area below 1, outside")
rows = [depth[:-1]]
inside = np.max(np.abs(at), axis=0) <= np.abs(stations).max()
distance = [np.hypot(at[0] - a[0], at[1] - a[1]) for a in model3d.AREAS]
areas = [d < model3d.AREA_RADIUS - 0.4 for d in distance]
areas.append(inside & (np.minimum(*distance) > model3d.AREA_RADIUS + 0.4))
fine = np.linspace(0, depth[-2], 400)
for area, color, label in zip(areas, ("C0", "C3", "0.5"), ("over the basin", "across the fault", "outside")):
    where = [v[area].mean() for v in at]  # any point well inside the area
    true = model3d.gamma(*(where if label != "outside" else (9.0, 9.0)), fine)
    ax.plot(true, fine, color=color, lw=1)
    median = np.array([np.median(found[:, :, k][area & both[:, :, k]]) for k in range(len(depth) - 1)])
    ax.plot(median, depth[:-1], "o--", color=color, ms=4, label=label)
    rows += [np.interp(depth[:-1], fine, true), median]
ax.plot([], [], color="k", lw=1, label="lines: true")
ax.set(xlim=(0.78, 1.22), ylim=(depth[-2] + 0.05, -0.05), xlabel="Vsh/Vsv", ylabel="Depth (km)")
ax.legend(frameon=False, loc="lower right")
panels.title(ax, "b", "Vsh/Vsv in the two areas")
for row in zip(*rows):
    print("  %4.2f   %5.3f %5.3f   %5.3f %5.3f   %5.3f %5.3f" % row)


def true_percent(x, y, z):
    return 100 * (model3d.gamma(x, y, z) - 1)


panels.true_and_found(fig, grid, "cdefgh", (x, y, depth), true_percent, 100 * (found - 1), DEPTHS, 15, stations,
                      "Vsh/Vsv − 1 (%)")  # fmt: skip
fig.savefig(figure)
print("figure: %s" % figure)
