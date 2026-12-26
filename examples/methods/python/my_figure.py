"""A figure of your own from the results of any areal array: copy this file and change it.

    python my_figure.py CONFIG OUT.png [--depth 0.4] [--from -4.5 -2] [--to 4.5 1.5]

It uses only swant.api, which reads the results, NumPy, SciPy and Matplotlib.
  (a) the correlations against distance, with the arrival times of two velocities
  (b) the phase velocities of all pairs, their median and the reference curve
  (c) a map slice of Vs at --depth (km)
  (d) a vertical section of Vs between two points, --from and --to (km east and north of the centre of the array)
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

from swant import api

BAND = 0.5, 2.0  # Hz, of the correlations drawn
SPEEDS = 1.0, 2.0  # km/s, of the lines in (a)

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("config")
ap.add_argument("out")
ap.add_argument("--depth", type=float, default=0.4)
ap.add_argument("--from", dest="start", type=float, nargs=2, default=(-4.5, -2), metavar=("EAST", "NORTH"))
ap.add_argument("--to", dest="end", type=float, nargs=2, default=(4.5, 1.5), metavar=("EAST", "NORTH"))
a = ap.parse_args()

# 1. Read the results.  The configuration tells where they are.
cfg = api.load_config(a.config)
lag, ccf, pairs, fs, _ = api.read_correlations(cfg)
table = api.read_dispersion(cfg)
reference = api.read_reference(cfg)
lon, lat, depth, values = api.read_model(cfg)
vs = values["vs_kms"].copy()
vs[values["dws"] == 0] = np.nan  # nodes no path constrains: keep them out of the range of the colours

# 2. Kilometres from the centre of the stations.
stations = {pairs["sta" + k][n]: (pairs["lon" + k][n], pairs["lat" + k][n]) for k in "12" for n in range(len(pairs))}
stations = np.array(list(stations.values()))
centre = stations.mean(axis=0)
km = 111.19 * np.array([np.cos(np.radians(centre[1])), 1])
stations = (stations - centre) * km
x, y = (lon - centre[0]) * km[0], (lat - centre[1]) * km[1]

fig, axs = plt.subplots(2, 2, figsize=(7.6, 6.6), layout="constrained")

# 3. (a) The correlations, filtered, the mean of the two sides, averaged in bins of distance.
ax = axs[0, 0]
f = np.fft.rfftfreq(len(lag), 1 / fs)
inside = np.clip(np.minimum((f - 0.8 * BAND[0]) / (0.2 * BAND[0]), (1.2 * BAND[1] - f) / (0.2 * BAND[1])), 0, 1)
wave = np.fft.irfft(np.fft.rfft(ccf, axis=1) * inside, len(lag), axis=1)
half = len(lag) // 2
wave = 0.5 * (wave[:, half:] + wave[:, half::-1])
top = pairs["dist_km"].max()
step = top / 25
for d in np.arange(step / 2, top, step):
    use = np.abs(pairs["dist_km"] - d) < step / 2
    if use.any():
        trace = np.mean(wave[use] / np.abs(wave[use]).max(axis=1, keepdims=True), axis=0)
        ax.plot(lag[half:], d + step * trace, "k", lw=0.7)
for v in SPEEDS:
    ax.plot([0, top / v], [0, top], "--", color="tab:red", lw=1)
    ax.text(top / v, 1.01 * top, "%g km/s" % v, color="tab:red", ha="center")
ax.set(xlim=(0, 1.3 * top / min(SPEEDS)), ylim=(0, 1.08 * top), xlabel="Lag (s)", ylabel="Distance (km)")
ax.set_title("(a) Correlations, %g–%g Hz" % BAND, loc="left")

# 4. (b) The dispersion curves.
ax = axs[0, 1]
table = table[np.isfinite(table["c_kms"])]
ax.plot(table["frequency_hz"], table["c_kms"], ".", color="0.75", ms=2, rasterized=True, label="pairs")
at = np.unique(table["frequency_hz"])
ax.plot(at, [np.median(table["c_kms"][table["frequency_hz"] == v]) for v in at], "ko-", ms=3, label="median")
ax.plot(reference["frequency_hz"], reference["c_ref_kms"], color="tab:red", lw=1.5, label="reference")
ax.set(xscale="log", xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)")
ax.set_xticks([0.5, 1, 2], ["0.5", "1", "2"])
ax.set_xticks([], minor=True)
ax.set_xlim(at[0] / 1.05, at[-1] * 1.05)
ax.legend(frameon=False)
ax.set_title("(b) Phase velocities", loc="left")

# 5. (c) A map slice, drawn between the nodes by linear interpolation.
ax = axs[1, 0]
k = int(np.argmin(np.abs(depth - a.depth)))
low, high = np.nanpercentile(vs[:, :, k], (2, 98))
im = ax.pcolormesh(x, y, values["vs_kms"][:, :, k].T, cmap="RdYlBu", vmin=low, vmax=high, shading="gouraud")
ax.plot(*stations.T, "^", mfc="w", mec="k", ms=4)
ax.plot(*np.transpose([a.start, a.end]), "k-", lw=1.5)
r = np.abs(stations).max() + 0.3
ax.set(aspect="equal", xlim=(-r, r), ylim=(-r, r), xlabel="East (km)", ylabel="North (km)")
ax.set_title("(c) Vs at %g km" % depth[k], loc="left")
fig.colorbar(im, ax=ax, label="Vs (km/s)", extend="both")

# 6. (d) A vertical section: the model at points along the line.
ax = axs[1, 1]
length = np.hypot(*np.subtract(a.end, a.start))
along, z = np.meshgrid(np.linspace(0, length, 201), np.linspace(0, depth[-2], 101), indexing="ij")
east, north = (a.start[n] + along / length * (a.end[n] - a.start[n]) for n in (0, 1))
section = RegularGridInterpolator((x, y, depth), values["vs_kms"])((east, north, z))
im = ax.pcolormesh(along, z, section, cmap="RdYlBu", shading="gouraud", rasterized=True)
ax.set(xlabel="Distance along the line (km)", ylabel="Depth (km)", ylim=(depth[-2], 0))
ax.set_title("(d) Vs along the black line", loc="left")
fig.colorbar(im, ax=ax, label="Vs (km/s)")

fig.savefig(a.out, dpi=200)
print("figure: %s" % a.out)
