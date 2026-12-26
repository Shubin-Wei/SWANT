"""The figure of the maps example: true and recovered phase-velocity maps at three periods, and their resolution.

python plot.py CONFIG OUT.png
"""

import os
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from swant import api
from swant.plotting.style import AMOUNT, CHANGE, colorbar, image, km_axes, map_panel, sheet, station_marks, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import modes  # noqa: E402
import panels  # noqa: E402

config, figure = sys.argv[1:]
cfg = api.load_config(config)
lon, lat, period, values = api.read_maps(cfg, "phase")
x, y = panels.grid_km(lon, lat)
stations = arrays.stations("quick")[0]
maps = np.load(os.path.join(modes.HERE, "maps_3d.npz"))
shown = [int(np.argmin(np.abs(period - p))) for p in (0.67, 1.0, 2.0)]
inside = np.max(np.abs(np.meshgrid(x, y, indexing="ij")), axis=0) <= np.abs(stations).max()

fig, axs, bars = sheet(3, 3, bars=(2,))
images = []
r = np.abs(stations).max() + 0.3
print("period_s, correlation and slope of the recovered on the true dc")
for k, p in enumerate(period):
    # the true map at this period, on the nodes of ours
    f = np.interp(np.log(1 / p), np.log(maps["freqs"]), np.arange(len(maps["freqs"])))
    j, w = int(f), f - int(f)
    c = (1 - w) * maps["c"][0, j] + w * maps["c"][0, min(j + 1, len(maps["freqs"]) - 1)]
    at_nodes = RegularGridInterpolator((maps["x"], maps["x"]), c)(tuple(np.meshgrid(x, y, indexing="ij")))
    v = values["v_kms"][:, :, k]
    one = np.median(at_nodes[inside])
    percent = [100 * (m / one - 1) for m in (at_nodes, v)]
    print("  %5.2f   %5.2f   %5.2f" % (p, *panels.fit(*percent, inside)))
    if k not in shown:
        continue
    column = shown.index(k)
    fields = ((maps["x"], maps["x"], c), (x, y, v), (x, y, values["resolution_km"][:, :, k]))
    for row, (a, b, field) in enumerate(fields):
        ax = axs[row, column]
        # velocities in percent of the true median, so that the three periods share one scale
        if row < 2:
            field = 100 * (field / one - 1)
        cmap, lim = (AMOUNT, (0.5, 3)) if row == 2 else (CHANGE, (-25, 25))
        if row < 2:
            images.append(map_panel(ax, a, b, field, cmap, lim, stations, (-r, r, -r, r)))
        else:  # white where the data resolve nothing, which splines cannot cross
            images.append(image(ax, a, b, field, cmap, lim))
            station_marks(ax, stations)
            ax.set(aspect="equal", xlim=(-r, r), ylim=(-r, r))
        km_axes(ax, row == 2, column == 0)
        title(ax, "abcdefghi"[3 * row + column], "%s, %.2g s" % (("True", "SWANT", "Resolution")[row], p))
for row, label in enumerate(("Change of c (%)", "Change of c (%)", "Width (km)")):
    colorbar(images[row], bars[row, 0], label)
panels.save(fig, figure)
