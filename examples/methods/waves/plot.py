"""The figure of the waves example: the two small bodies as rays and as waves recover them, and why they differ.

    python plot.py CONFIG_RAYS CONFIG_WAVES TIMES.csv OUT.png        and OUT_maps.png
Prints the numbers too.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402
from make_correlations import BODIES, BOTTOM, SLOWER, inside, vs_percent  # noqa: E402

from swant import api  # noqa: E402
from swant.plotting.style import BLUE, GREY, INK, RED, colorbar, km_axes, sheet, title  # noqa: E402

SHOWN, LIM = 0.4, 20  # km, the depth of the maps, and % of their colours
stations = arrays.stations("quick")[0]
fine = np.linspace(-8.5, 8.5, 681)
maps = [("True", fine, fine, vs_percent(*np.meshgrid(fine, fine, indexing="ij"), SHOWN))]
curves = []
for name, path in zip(("rays", "waves"), sys.argv[1:3]):
    lon, lat, depth, values = api.read_model(api.load_config(path))
    x, y = panels.grid_km(lon, lat)
    at = np.meshgrid(x, y, indexing="ij")
    # percent of the median outside the bodies, over the area of the stations
    outside = (inside(*at) == 0) & (np.hypot(*at) < np.hypot(*stations.T).max())
    v = values["vs_kms"]
    found = 100 * (v / np.median(v[outside], axis=0) - 1)
    maps.append((name.capitalize(), x, y, found[:, :, int(np.argmin(np.abs(depth - SHOWN)))]))
    # the mean over the inner half of each body
    core = [found[np.hypot(at[0] - a, at[1] - b) < 0.35 * d].mean(axis=0) for a, b, d in BODIES]
    curves.append((name, depth, core))
    print("%s: mean dVs in the bodies of %g and %g km (%%; true %g down to %g km)"
          % (name, BODIES[0][2], BODIES[1][2], -100 * SLOWER, BOTTOM))  # fmt: skip
    print("\n".join("  %4.1f km  %6.1f  %6.1f" % (z, *c) for z, *c in zip(depth[:-1], *core) if z < 2))
    rest = found[outside, :-1]
    print("  spread outside the bodies: " + ", ".join("%.1f" % s for s in rest.std(axis=0)[depth[:-1] < 2]))
fig, axs, bar = sheet(1, 3, foot=True)
for column, (name, x, y, v) in enumerate(maps):
    ax = axs[0, column]
    im = panels.slice_map(ax, x, y, v, LIM, stations)
    turn = np.linspace(0, 2 * np.pi, 100)
    for a, b, d in BODIES:
        ax.plot(a + d / 2 * np.cos(turn), b + d / 2 * np.sin(turn), "--", color=INK, lw=0.7)
    title(ax, "abc"[column], "%s, %g km" % (name, SHOWN))
    km_axes(ax, True, column == 0)
colorbar(im, bar, "Change of Vs (%)")
panels.save(fig, sys.argv[4], "maps")

fig, axs, _ = sheet(1, 3, 1.25, gap=0.55)
ax = axs[0, 0]
times = np.genfromtxt(sys.argv[3], delimiter=",", names=True)
for (_, _, size), style in zip(BODIES, ("o-", "s--")):
    t = times[times["diameter_km"] == size]
    ax.plot(
        t["wavelength_km"] / size, t["delay_of_wave_over_ray"], style, color=INK, ms=3.5, lw=1, label="%g km" % size
    )
    print("%g km: delay of the wave / delay of the ray at wavelengths" % size,
          ", ".join("%.1f km %.2f" % v for v in zip(t["wavelength_km"][::3], t["delay_of_wave_over_ray"][::3])))  # fmt: skip
ax.axhline(1, color=GREY, lw=0.8)
panels.log_ticks(ax, 0.5, 5.5)
ax.set(xlabel="Wavelength / diameter", ylabel="Delay of the wave / of the ray", ylim=(0, 2))
ax.legend(title="diameter", loc="upper right")
title(ax, "a", "Delay behind a body")
for k, (_, _, size) in enumerate(BODIES):
    ax = axs[0, k + 1]
    ax.plot([-100 * SLOWER, -100 * SLOWER, 0, 0], [0, BOTTOM, BOTTOM, 2], color=INK, lw=1.2, label="true")
    for (name, depth, core), color in zip(curves, (RED, BLUE)):
        ax.plot(core[k][:-1], depth[:-1], "o-", color=color, ms=3.5, label=name)
    ax.set(xlim=(-19, 5), ylim=(1.6, -0.05), xlabel="Change of Vs (%)", ylabel="Depth (km)")
    ax.set_yticks([0, 0.5, 1, 1.5])
    title(ax, "bc"[k], "In the %g km body" % size)
    if k == 0:
        ax.legend(loc="lower left")
panels.save(fig, sys.argv[4])
