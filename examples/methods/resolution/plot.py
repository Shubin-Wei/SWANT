"""The figure of the resolution example: the averaging kernels at the centre of the array, and the model there against
the true model averaged with them.

    python plot.py CONFIG OUT.png
"""

import os
import sys

import h5py
import numpy as np

from swant import api
from swant.plotting.style import BLUE, CHANGE, GREY, INK, RED, colorbar, image, km_axes, sheet, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTHS = 0.4, 1.0  # km, the nodes whose kernels are drawn
config, figure = sys.argv[1:]
cfg = api.load_config(config)
folder = os.path.join(cfg["output_dir"], "5_resolution", "data")
with h5py.File(os.path.join(folder, "centre_kernels.h5"), "r") as h:
    kernels, depth, node = h["kernels"][:], h["depth_km"][:], h["node_lon_lat"][:]  # [node depth, depth, lon, lat]
    x, y = panels.grid_km(h["lon"][:], h["lat"][:])
x0, y0 = (float(v[0]) for v in panels.grid_km(node[:1], node[1:]))
start = np.loadtxt(os.path.join(cfg["output_dir"], "4_inv", "data", "start_model.csv"), delimiter=",", skiprows=1)

# the true Vs on the nodes: the least-squares fit by the profiles, linear between the nodes, that the inversion uses
z = np.arange(0.0025, start[-1, 0], 0.005)
linear = np.array([np.interp(z, start[:, 0], unit) for unit in np.eye(len(start))]).T
at = np.meshgrid(x, y, indexing="ij")
layers = np.array([model3d.vs(*at, q).ravel() for q in z])
true = np.linalg.lstsq(linear, layers, rcond=None)[0][:-1].reshape(kernels.shape[1:])
# what the inversion can see of it: the starting model plus the true perturbation averaged with the kernel of the node
vs0 = start[:-1, 1]
averaged = vs0 * (1 + np.sum(kernels * (true / vs0[:, None, None] - 1), axis=(1, 2, 3)))
lon, lat, _, values = api.read_model(cfg)
found = values["vs_kms"][np.argmin(np.abs(lon - node[0])), np.argmin(np.abs(lat - node[1])), :-1]

fig, axs, bars = sheet(2, 3, 1.2, bars=(1,), gap=0.62, between=0.5)
stations = arrays.stations("quick")[0]
fine = np.linspace(-6, 6, 241)
fine_at = np.meshgrid(fine, fine, indexing="ij")
for row, zk in enumerate(DEPTHS):
    k = int(np.argmin(np.abs(depth - zk)))
    kernel = kernels[k] / np.abs(kernels[k]).max()
    ax = axs[row, 0]
    flat = kernel.sum(axis=0) / np.abs(kernel.sum(axis=0)).max()
    panels.slice_map(ax, x, y[::-1], flat[:, ::-1], 1, stations)  # stored from north to south
    ax.contour(
        fine,
        fine,
        model3d.anomaly(*fine_at, zk).T,
        levels=[-0.05, 0.05],
        colors=INK,
        linestyles="dashed",
        linewidths=0.7,
    )
    ax.plot(x0, y0, "+", color=RED, ms=8, mew=1.4)
    km_axes(ax)
    title(ax, "ad"[row], "Kernel, node at %g km" % zk)
    ax = axs[row, 1]
    im = image(ax, x, depth, kernel[:, :, int(np.argmin(np.abs(y - y0)))].T, CHANGE, (-1, 1))
    ax.plot(x0, zk, "+", color=RED, ms=8, mew=1.4)
    ax.set(xlim=(x0 - 3, x0 + 3), ylim=(depth[-1], 0), xlabel="East (km)", ylabel="Depth (km)")
    colorbar(im, bars[row, 0], "", "neither", [-1, 0, 1])  # 1: the largest weight
    title(ax, "be"[row], "West–east section")

ax = axs[0, 2]
ax.step(model3d.vs(x0, y0, z), z, color=GREY, lw=1.2, label="true")
ax.plot(averaged, depth, "s-", color=BLUE, ms=4, lw=1, label="true, averaged")
ax.plot(found, depth, "o--", color=RED, ms=4, lw=1, label="SWANT")
ax.set(ylim=(depth[-1] + 0.95, -0.05), xlabel="Vs (km/s)", ylabel="Depth (km)")
ax.legend(loc="lower left", bbox_to_anchor=(-0.02, -0.02), handlelength=1.2)
title(ax, "c", "Vs at the cross")

table = np.genfromtxt(os.path.join(folder, "resolution.csv"), delimiter=",", names=True)
ax = axs[1, 2]
for column, style, color, text in (
    ("depth_thickness_km", "o-", INK, "thickness"),
    ("horizontal_resolution_km", "s--", BLUE, "width"),
):
    ax.plot([np.nanmedian(table[column][table["depth_km"] == d]) for d in np.unique(table["depth_km"])],
            np.unique(table["depth_km"]), style, color=color, ms=4, label=text)  # fmt: skip
ax.set(ylim=(depth[-1] + 0.05, -0.05), xlim=(0, 4.4), xlabel="Averaged over (km)", ylabel="Depth of the node (km)")
ax.legend(loc="upper right")
title(ax, "f", "All nodes, medians")

print("Vs (km/s) at the node nearest the centre: depth_km, true, true averaged with the kernel, SWANT")
for row in zip(depth, model3d.vs(x0, y0, depth), averaged, found):
    print("  %4.1f   %5.2f   %5.2f   %5.2f" % row)
panels.save(fig, figure)
