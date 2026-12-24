"""The figure of the quick example, from the results read with swant.api (docs/api.md).

python plot.py CONFIG OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import arrays  # noqa: E402
import model3d  # noqa: E402  the true model
import panels  # noqa: E402

DEPTHS = 0.2, 0.4, 1.0  # km, nodes of the model
config, figure = sys.argv[1:]
cfg = api.load_config(config)
stations = arrays.stations("quick")[0]

fig = plt.figure(figsize=(7.5, 8.2))
top = fig.add_gridspec(1, 2, left=0.09, right=0.97, top=0.96, bottom=0.65, wspace=0.28)
grid = fig.add_gridspec(2, 4, left=0.09, right=0.92, top=0.55, bottom=0.06, width_ratios=[1, 1, 1, 0.06], hspace=0.16)

# (a) the correlations against distance: the mean of the pairs in each bin of 0.5 km, 0.5-1 Hz
lag, ccf, pairs, fs, _ = api.read_correlations(cfg)
spectrum, f = np.fft.rfft(ccf, axis=1), np.fft.rfftfreq(len(lag), 1 / fs)
band = np.fft.irfft(spectrum * np.exp(-(((f - 0.75) / 0.25) ** 2)), len(lag), axis=1)
band /= np.abs(band).max(axis=1, keepdims=True)
bins = np.floor(pairs["dist_km"] / 0.5).astype(int)
keep = np.unique(bins)
ax = fig.add_subplot(top[0])
image = np.array([band[bins == k].mean(axis=0) for k in keep])
ax.pcolormesh(lag, 0.5 * keep + 0.25, image, cmap="RdBu_r", vmin=-0.8, vmax=0.8, shading="gouraud", rasterized=True)
ax.set(xlim=(-15, 15), ylim=(1.3, 13), xlabel="Lag (s)", ylabel="Distance (km)")
panels.title(ax, "a", "correlations, 0.5–1 Hz")

# (b) the phase velocities of all pairs
table, ref = api.read_dispersion(cfg), api.read_reference(cfg)
ax = fig.add_subplot(top[1])
for i in np.unique(np.char.add(table["sta1"], table["sta2"]), return_inverse=True)[1:]:
    order = np.argsort(i, kind="stable")
    for rows in np.split(table[order], np.flatnonzero(np.diff(i[order])) + 1):
        ax.plot(rows["frequency_hz"], rows["c_kms"], color="0.55", lw=0.4, alpha=0.5)
ax.plot([], [], color="0.55", lw=0.8, label="each pair")
ax.plot(ref["frequency_hz"], ref["c_ref_kms"], "k", lw=1.6, label="reference (F-J spectrum)")
panels.log_ticks(ax, 0.45, 3)
ax.set(xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)")
ax.legend(frameon=False)
panels.title(ax, "b", "phase velocities")

# (c-h) the true and the recovered Vs, in percent of the velocity outside the structures
lon, lat, depth, values = api.read_model(cfg)
x, y = panels.grid_km(lon, lat)
found = panels.percent(values["vs_kms"], x, y, depth, values["dws"] > 0)


def true(x, y, z):
    return 100 * model3d.anomaly(x, y, z)


panels.true_and_found(fig, grid, "cdefgh", (x, y, depth), true, found, DEPTHS, 30, stations)
fig.savefig(figure)

print("recovered against true Vs perturbation (nodes with data): depth_km, correlation, slope")
at = np.meshgrid(x, y, indexing="ij")
for k, z in enumerate(depth[:-1]):
    r, slope = panels.fit(true(*at, z), found[:, :, k], values["dws"][:, :, k] > 0)
    if np.isfinite(r):  # no structures below 1.8 km
        print("  %4.1f   %5.2f   %5.2f" % (z, r, slope))
print("figure: %s" % figure)
