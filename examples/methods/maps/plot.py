"""The figure of the maps example: true and recovered phase-velocity maps at three periods, and their resolution.

python plot.py CONFIG OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

from swant import api
from swant.plotting.style import PERTURBATION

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

fig, axs = plt.subplots(3, 4, figsize=(8.2, 7.0), width_ratios=[1, 1, 1, 0.05], gridspec_kw=dict(
    left=0.08, right=0.91, top=0.96, bottom=0.07, hspace=0.18, wspace=0.12))  # fmt: skip
wide = []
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
    for r, (a, b, field) in enumerate(fields):
        ax = axs[r, column]
        # velocities in percent of the true median, so that the three periods share one scale
        field, lim, cmap = (
            (field, (0.5, 3), "viridis_r") if r == 2 else (100 * (field / one - 1), (-20, 20), PERTURBATION)
        )
        im = ax.pcolormesh(a, b, field.T, cmap=cmap, vmin=lim[0], vmax=lim[1], shading="gouraud", rasterized=True)
        ax.plot(*stations.T, "^", ms=3, mfc="none", mec="k", mew=0.6)
        ax.set(aspect="equal", xlim=(-6, 6), ylim=(-6, 6), xticks=(-4, 0, 4), yticks=(-4, 0, 4))
        ax.tick_params(labelbottom=r == 2, labelleft=column == 0)
        panels.title(ax, "abcdefghi"[3 * r + column], "%s, %.2g s" % (("true", "swant maps", "resolution")[r], p))
        wide.append(im)
for ax in axs[:, 0]:
    ax.set_ylabel("North (km)")
for ax in axs[2, :3]:
    ax.set_xlabel("East (km)")
for r, label in enumerate(("dc (%)", "dc (%)", "Width (km)")):
    fig.colorbar(wide[r], cax=axs[r, 3], extend="both").set_label(label)
fig.savefig(figure)
print("figure: %s" % figure)
