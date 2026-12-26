"""The figure of the home page: correlations, F-J spectrum and Vs model of one array (part 2 of the areal example).

python docs/scripts/home_figure.py WORK/part2/output [OUT]        OUT: docs/figures/home.png
"""

import sys
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np

from swant import api
from swant.plotting.style import ENERGY, SEIS, WAVES

DOCS = Path(__file__).parents[1]
sys.path.insert(0, str(DOCS.parent / "examples" / "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

BAND = 0.5, 1.5  # Hz, of the correlations
DEPTH = 0.4  # km, of the map
plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "legend.fontsize": 12})

output = Path(sys.argv[1])
out = sys.argv[2] if len(sys.argv) > 2 else DOCS / "figures" / "home.png"
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3), layout="constrained", width_ratios=[1, 1, 1.12])

lag, ccf, pairs, fs, _ = api.read_correlations(output / "2_cc" / "data" / "stack.h5")
f = np.fft.rfftfreq(len(lag), 1 / fs)
inside = np.clip(np.minimum((f - 0.7 * BAND[0]) / (0.3 * BAND[0]), (1.3 * BAND[1] - f) / (0.3 * BAND[1])), 0, 1)
wave = np.fft.irfft(np.fft.rfft(ccf, axis=1) * inside, len(lag), axis=1)
wave /= np.abs(wave).max(axis=1, keepdims=True)
bins = np.round(pairs["dist_km"] / 0.25).astype(int)
keep = np.unique(bins)
mean = np.array([wave[bins == k].mean(axis=0) for k in keep])
mean /= np.abs(mean).max(axis=1, keepdims=True)
ax = axes[0]
ax.pcolormesh(lag, 0.25 * keep, mean, cmap=WAVES, vmin=-0.8, vmax=0.8, shading="gouraud", rasterized=True)
ax.set(xlim=(-12, 12), ylim=(1.5, 16), xlabel="Lag (s)", ylabel="Distance (km)", title="Correlations")

with h5py.File(output / "3_disp" / "data" / "fj.h5") as h:
    freqs, c, image = h["freqs"][:], h["c"][:], h["image"][:]
reference = api.read_reference(output / "3_disp" / "data" / "reference.csv")
ax = axes[1]
ax.pcolormesh(
    freqs,
    c,
    (image / image.max(axis=1, keepdims=True)).T,
    cmap=ENERGY,
    vmin=0,
    vmax=1,
    shading="gouraud",
    rasterized=True,
)
ax.plot(reference["frequency_hz"], reference["c_ref_kms"], "k", lw=2, label="fundamental mode")
panels.log_ticks(ax, freqs[0], freqs[-1])
ax.set(xlim=(freqs[0], freqs[-1]), ylim=(0.6, 4), xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)")
ax.set_title("Dispersion")
ax.legend(frameon=False)

lon, lat, depth, values = api.read_model(output / "4_inv" / "data" / "vs_model.csv")
x, y = panels.grid_km(lon, lat)
k = np.argmin(abs(depth - DEPTH))
vs = values["vs_kms"][:, :, k]
stations = arrays.stations("areal")[0]
reach = np.abs(stations).max() + 0.2
ax = axes[2]
low, high = np.percentile(vs[np.ix_(abs(x) < reach, abs(y) < reach)], (2, 98))
image = ax.pcolormesh(x, y, vs.T, cmap=SEIS, vmin=low, vmax=high, shading="gouraud", rasterized=True)
ax.plot(*stations.T, "^", ms=3.5, mfc="none", mec="k", mew=0.6)
ax.set(aspect="equal", xlim=(-reach, reach), ylim=(-reach, reach), xticks=(-5, 0, 5), yticks=(-5, 0, 5))
ax.set(xlabel="East (km)", ylabel="North (km)", title="Vs at %g km depth" % depth[k])
fig.colorbar(image, ax=ax, extend="both", shrink=0.9).set_label("Vs (km/s)")
fig.savefig(out, dpi=150)
print(out)
