"""The figure of the home page: correlations, F-J spectrum and Vs model of one array (part 2 of the areal example).

python docs/scripts/home_figure.py WORK/part2/output [OUT]        OUT: docs/figures/home.png
"""

import sys
from pathlib import Path

import h5py
import numpy as np

from swant import api
from swant.plotting.style import (  # noqa: E402
    CHANGE,
    ENERGY,
    INK,
    VELOCITY,
    colorbar,
    image,
    km_axes,
    map_panel,
    save,
    sheet,
    title,
    velocity_range,
)  # fmt: skip

DOCS = Path(__file__).parents[1]
sys.path.insert(0, str(DOCS.parent / "examples" / "scripts"))
import arrays  # noqa: E402
import panels  # noqa: E402

BAND = 0.5, 1.5  # Hz, of the correlations
DEPTH = 0.4  # km, of the map

output = Path(sys.argv[1])
out = sys.argv[2] if len(sys.argv) > 2 else DOCS / "figures" / "home.png"
fig, axes, bars = sheet(1, 3, bars=(2,), gap=0.5, left=0.45)

lag, ccf, pairs, fs, _ = api.read_correlations(output / "2_cc" / "data" / "stack.h5")
f = np.fft.rfftfreq(len(lag), 1 / fs)
inside = np.clip(np.minimum((f - 0.7 * BAND[0]) / (0.3 * BAND[0]), (1.3 * BAND[1] - f) / (0.3 * BAND[1])), 0, 1)
wave = np.fft.irfft(np.fft.rfft(ccf, axis=1) * inside, len(lag), axis=1)
wave /= np.abs(wave).max(axis=1, keepdims=True)
bins = np.round(pairs["dist_km"] / 0.25).astype(int)
keep = np.unique(bins)
mean = np.array([wave[bins == k].mean(axis=0) for k in keep])
mean /= np.abs(mean).max(axis=1, keepdims=True)
ax = axes[0, 0]
image(ax, lag, 0.25 * keep, mean.T, CHANGE, (-1, 1))
ax.set(xlim=(-12, 12), ylim=(1.5, 16), xlabel="Lag (s)", ylabel="Distance (km)")
title(ax, "", "Correlations")

with h5py.File(output / "3_disp" / "data" / "fj.h5") as h:
    freqs, c, energy = h["freqs"][:], h["c"][:], h["image"][:]
reference = api.read_reference(output / "3_disp" / "data" / "reference.csv")
ax = axes[0, 1]
image(ax, freqs, c, energy / energy.max(axis=1, keepdims=True), ENERGY, (0, 1))
ax.plot(reference["frequency_hz"], reference["c_ref_kms"], color=INK, lw=1.8, label="fundamental mode")
panels.log_ticks(ax, freqs[0], freqs[-1])
ax.set(xlim=(freqs[0], freqs[-1]), ylim=(0.6, 4), xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)")
title(ax, "", "Dispersion")
ax.legend(loc="upper right")

lon, lat, depth, values = api.read_model(output / "4_inv" / "data" / "vs_model.csv")
x, y = panels.grid_km(lon, lat)
k = np.argmin(abs(depth - DEPTH))
vs = values["vs_kms"][:, :, k]
stations = arrays.stations("areal")[0]
r = np.abs(stations).max() + 0.3
ax = axes[0, 2]
lim = velocity_range(vs[np.ix_(abs(x) < r, abs(y) < r)])
im = map_panel(ax, x, y, vs, VELOCITY, lim, stations, (-r, r, -r, r))
km_axes(ax)
title(ax, "", "Vs at %g km depth" % depth[k])
colorbar(im, bars[0, 0], "Vs (km/s)")
print(save(fig, str(out).removesuffix(".png")))
