"""The figure of the noise direction example: the energy of the noise against the azimuth it comes from, true and as
swant disp estimates it, and the error of the phase velocities against the azimuth of the path, before and after the
correction.

    python plot.py CONFIG CONFIG_CORRECTED OUT.png
"""

import os
import sys

import h5py
import matplotlib.pyplot as plt
import numpy as np

from swant import api

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "scripts"), HERE]
import make_correlations  # noqa: E402  the true noise
import panels  # noqa: E402
import truth  # noqa: E402

CLASSES = ((2, 3), (4.5, 7))  # lengths of the paths in wavelengths
WIDTH = 20  # degrees of azimuth
before, after, figure = sys.argv[1:]
fig = plt.figure(figsize=(8.6, 3.5))
grid = fig.add_gridspec(1, 3, left=0.04, right=0.985, top=0.88, bottom=0.15, wspace=0.42, width_ratios=[1, 1.25, 1.25])

ax = fig.add_subplot(grid[0], projection="polar")
ax.set(theta_zero_location="N", theta_direction=-1)
theta = np.arange(0, 361)
true = make_correlations.energy(theta)
ax.plot(np.radians(theta), true / true[:-1].mean(), "k", lw=1.6, label="true")
cfg = api.load_config(after)
with h5py.File(os.path.join(cfg["output_dir"], "3_disp", "data", "measurements.h5"), "r") as h:
    energy, azimuth = h["noise_energy"][:], h["noise_azimuth_deg"][:]
have = np.isfinite(energy).all(axis=1)
low, mid, high = np.percentile(energy[have], [16, 50, 84], axis=0)
around = np.radians(np.r_[azimuth, azimuth[0]])
ax.fill_between(around, np.r_[low, low[0]], np.r_[high, high[0]], color="C0", alpha=0.25, lw=0)
ax.plot(around, np.r_[mid, mid[0]], "C0", lw=1.4, label="estimated")
ax.set_xticks(np.radians([0, 90, 180, 270]), ["N", "E", "S", "W"])
ax.set_yticks([1, 2, 3], ["1", "2", "3"])
ax.set_rlabel_position(70)
ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.55, -0.2))
panels.title(ax, "a", "energy of the noise by azimuth")

errors = {name: truth.errors(api.load_config(path)) for name, path in (("measured", before), ("corrected", after))}
centres = np.arange(WIDTH / 2, 180, WIDTH)
print("median error of c (%) by azimuth of the path, " + ", ".join("%g" % c for c in centres))
for k, (lo, hi) in enumerate(CLASSES):
    ax = fig.add_subplot(grid[k + 1])
    for (name, (table, error, path)), color, marker in zip(errors.items(), ("C3", "C0"), "os"):
        waves = path["distance"] * table["frequency_hz"] / table["c_kms"]
        use = (waves >= lo) & (waves < hi)
        bins = (path["azimuth"][use] % 180 // WIDTH).astype(int)
        q = np.array([np.percentile(error[use][bins == b], [16, 50, 84]) for b in range(centres.size)]).T
        ax.errorbar(centres + (-2, 2)[name == "corrected"], q[1], [q[1] - q[0], q[2] - q[1]], color=color, fmt=marker + "-",
                    ms=4, lw=1.2, elinewidth=0.8, label=name)  # fmt: skip
        print("%g-%g wavelengths, %-9s" % (lo, hi, name), " ".join("%5.2f" % v for v in q[1]),
              " median |error| %.2f, %d values" % (np.median(np.abs(error[use])), use.sum()))  # fmt: skip
    ax.axhline(0, color="k", lw=0.7)
    ax.axvline(make_correlations.LOUDEST % 180, color="0.6", ls=":", lw=1.2)
    ax.set(xlim=(0, 180), xticks=range(0, 181, 45), ylim=(-2, 2), xlabel="Azimuth of the path (°)")
    ax.set_ylabel("Error of c (%)")
    ax.legend(frameon=False, loc="upper right")
    panels.title(ax, "bc"[k], "paths of %g–%g wavelengths" % (lo, hi))
fig.savefig(figure)
print("figure: %s" % figure)
