"""The figure of the waves example: the two small bodies as rays and as waves recover them, and why they differ.

    python plot.py CONFIG_RAYS CONFIG_WAVES TIMES.csv OUT.png
Prints the numbers too.
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402
from make_correlations import BODIES, BOTTOM, SLOWER, inside, vs_percent  # noqa: E402

from swant import api  # noqa: E402

SHOWN, LIM = 0.4, 15  # km, the depth of the maps, and % of their colours
stations = arrays.stations("quick")[0]
fig = plt.figure(figsize=(8.4, 6.3))
top = fig.add_gridspec(1, 4, left=0.07, right=0.92, top=0.95, bottom=0.58, width_ratios=[1, 1, 1, 0.05], wspace=0.12)
low = fig.add_gridspec(1, 3, left=0.07, right=0.98, top=0.44, bottom=0.08, width_ratios=[1.25, 1, 1], wspace=0.3)
fine = np.linspace(-6, 6, 241)
maps = [("true", fine, fine, vs_percent(*np.meshgrid(fine, fine, indexing="ij"), SHOWN))]
curves = []
for name, path in zip(("rays", "waves"), sys.argv[1:3]):
    lon, lat, depth, values = api.read_model(api.load_config(path))
    x, y = panels.grid_km(lon, lat)
    at = np.meshgrid(x, y, indexing="ij")
    # percent of the median outside the bodies, over the area of the stations
    outside = (inside(*at) == 0) & (np.hypot(*at) < np.hypot(*stations.T).max())
    v = values["vs_kms"]
    found = 100 * (v / np.median(v[outside], axis=0) - 1)
    maps.append((name, x, y, found[:, :, int(np.argmin(np.abs(depth - SHOWN)))]))
    # the mean over the inner half of each body
    core = [found[np.hypot(at[0] - a, at[1] - b) < 0.35 * d].mean(axis=0) for a, b, d in BODIES]
    curves.append((name, depth, core))
    print("%s: mean dVs in the bodies of %g and %g km (%%; true %g down to %g km)"
          % (name, BODIES[0][2], BODIES[1][2], -100 * SLOWER, BOTTOM))  # fmt: skip
    print("\n".join("  %4.1f km  %6.1f  %6.1f" % (z, *c) for z, *c in zip(depth[:-1], *core) if z < 2))
    rest = found[outside, :-1]
    print("  spread outside the bodies: " + ", ".join("%.1f" % s for s in rest.std(axis=0)[depth[:-1] < 2]))
for column, (name, x, y, v) in enumerate(maps):
    ax = fig.add_subplot(top[column])
    im = panels.slice_map(ax, x, y, v, LIM, stations)
    turn = np.linspace(0, 2 * np.pi, 100)
    for a, b, d in BODIES:
        ax.plot(a + d / 2 * np.cos(turn), b + d / 2 * np.sin(turn), "k", lw=0.8)
    panels.title(ax, "abc"[column], "%s, %g km" % (name, SHOWN))
    ax.tick_params(labelleft=column == 0)
    ax.set(xlabel="East (km)", ylabel="" if column else "North (km)")
fig.colorbar(im, cax=fig.add_subplot(top[3]), extend="both").set_label("dVs (%)")

ax = fig.add_subplot(low[0])
times = np.genfromtxt(sys.argv[3], delimiter=",", names=True)
for (_, _, size), style in zip(BODIES, ("o-", "s--")):
    t = times[times["diameter_km"] == size]
    ax.plot(
        t["wavelength_km"] / size, t["delay_of_wave_over_ray"], style, color="k", ms=3.5, lw=1, label="%g km" % size
    )
    print("%g km: delay of the wave / delay of the ray at wavelengths" % size,
          ", ".join("%.1f km %.2f" % v for v in zip(t["wavelength_km"][::3], t["delay_of_wave_over_ray"][::3])))  # fmt: skip
ax.axhline(1, color="0.5", lw=0.8)
panels.log_ticks(ax, 0.2, 5.5)
ax.set(xlabel="Wavelength / diameter of the body", ylabel="Delay of the wave / of the ray", ylim=(0, 2))
ax.legend(frameon=False, title="diameter", title_fontsize=8.5, loc="lower left")
panels.title(ax, "d", "delays behind the bodies")
for k, (_, _, size) in enumerate(BODIES):
    ax = fig.add_subplot(low[k + 1])
    ax.plot([-100 * SLOWER, -100 * SLOWER, 0, 0], [0, BOTTOM, BOTTOM, 2], "k", lw=1.2, label="true")
    for (name, depth, core), color in zip(curves, ("C1", "C0")):
        ax.plot(core[k][:-1], depth[:-1], "o-", color=color, ms=3.5, label=name)
    ax.set(xlim=(-19, 5), ylim=(1.6, -0.05), xlabel="Mean dVs (%)", ylabel="" if k else "Depth (km)")
    ax.tick_params(labelleft=k == 0)
    panels.title(ax, "ef"[k], "in the %g km body" % size)
    if k == 0:
        ax.legend(frameon=False, loc="lower left")
fig.savefig(sys.argv[4])
print("figure: %s" % sys.argv[4])
