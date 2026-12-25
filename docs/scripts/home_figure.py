"""The figure of the home page: the true and the recovered Vs of the areal example, at one depth and in one section.

    python docs/scripts/home_figure.py VS_MODEL [OUT]

VS_MODEL: part2/output/4_inv/data/vs_model.csv in the work folder of the areal example; OUT: docs/figures/home.png.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

from swant import api

DOCS = Path(__file__).parents[1]
sys.path.insert(0, str(DOCS.parent / "examples" / "scripts"))
import arrays  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTH = 0.3  # km, a node of the model
EAST = -2.0  # km, the section from south to north through the basin and the pluton
LIMIT = 30  # percent
plt.rcParams.update({"font.size": 15, "axes.titlesize": 16})

out = sys.argv[2] if len(sys.argv) > 2 else DOCS / "figures" / "home.png"
lon, lat, depth, values = api.read_model(sys.argv[1])
x, y = panels.grid_km(lon, lat)
found = panels.percent(values["vs_kms"], x, y, depth, values["dws"] > 0)
stations = arrays.stations("areal")[0]
reach = np.abs(stations).max() + 0.3

east, north = np.linspace(-reach, reach, 301), np.linspace(-reach, reach, 301)
down = np.linspace(0, 1.75, 176)
at = RegularGridInterpolator((x, y, depth[:-1]), found, bounds_error=False, fill_value=None)
model = {
    "true": lambda *p: 100 * model3d.anomaly(*p),
    "recovered": lambda *p: at(np.stack(np.broadcast_arrays(*p), axis=-1)),
}

fig = plt.figure(figsize=(9.6, 7.0))
grid = fig.add_gridspec(2, 3, left=0.08, right=0.91, top=0.95, bottom=0.09, wspace=0.08, hspace=0.32,
                        width_ratios=[1, 1, 0.05], height_ratios=[1, 0.36])  # fmt: skip
style = dict(cmap=panels.PERTURBATION, vmin=-LIMIT, vmax=LIMIT, shading="gouraud", rasterized=True)
for column, (name, percent) in enumerate(model.items()):
    ax = fig.add_subplot(grid[0, column])
    image = ax.pcolormesh(east, north, percent(*np.meshgrid(east, north), DEPTH), **style)
    ax.plot(*stations.T, "^", ms=4.5, mfc="none", mec="k", mew=0.6)
    ax.axvline(EAST, color="k", ls="--", lw=1.2)
    ax.set(aspect="equal", xlim=(-reach, reach), ylim=(-reach, reach), xticks=(-5, 0, 5), yticks=(-5, 0, 5))
    ax.set(title="%s Vs, %g km deep" % (name.capitalize(), DEPTH), xlabel="East (km)")
    below = fig.add_subplot(grid[1, column])
    below.pcolormesh(north, down, percent(EAST, *np.meshgrid(north, down)), **style)
    below.set(xlim=(-reach, reach), ylim=(1.75, 0), xticks=(-5, 0, 5), yticks=(0, 0.5, 1, 1.5), xlabel="North (km)")
    below.set_title("%s, along the dashed line" % name.capitalize())
    for a, label in ((ax, "North (km)"), (below, "Depth (km)")):
        a.tick_params(labelleft=column == 0)
        a.set_ylabel("" if column else label)
bar = fig.colorbar(image, cax=fig.add_subplot(grid[:, 2]), ticks=(-30, -15, 0, 15, 30))
bar.set_label("Vs perturbation (%)")
fig.savefig(out, dpi=150)
print(out)
