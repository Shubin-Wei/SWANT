"""The figure of the reference example: the check of three reference curves against the measured group velocities, and
the errors of the phase velocities measured with each.

    python plot.py CONFIG_QUICK CONFIG_WRONG CONFIG_MODEL OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import panels  # noqa: E402
import truth  # noqa: E402

NAMES = "F-J spectrum", "wrong curve", "1-D model"
fig, axs = plt.subplots(2, 3, figsize=(8.4, 5.6), sharex=True, sharey="row", gridspec_kw=dict(
    left=0.08, right=0.985, top=0.94, bottom=0.09, wspace=0.08, hspace=0.2))  # fmt: skip
print(
    "reference, phase velocities, median |error| (%), share off by more than 5 % (%), largest difference in the check (%)"
)
for k, (name, path) in enumerate(zip(NAMES, sys.argv[1:4])):
    cfg = api.load_config(path)
    check = np.genfromtxt(
        os.path.join(cfg["output_dir"], "3_disp", "data", "reference_check.csv"), delimiter=",", names=True
    )
    f, limit, group = check["frequency_hz"], check["limit_percent"] / 100, check["c_from_group_kms"]
    ax = axs[0, k]
    ax.fill_between(f, group * (1 - limit), group * (1 + limit), color="0.85", lw=0, label="difference allowed")
    ax.plot(f, group, "k", lw=1.6, label="from the group velocities")
    ref = api.read_reference(cfg)
    ax.plot(ref["frequency_hz"], ref["c_ref_kms"], "C3", lw=1.6, label="reference")
    panels.title(ax, "abc"[k], name)
    table, error, _ = truth.errors(cfg)
    ax = axs[1, k]
    ax.plot(table["frequency_hz"] * 1.012 ** np.random.default_rng(0).uniform(-1, 1, len(error)), error, ".", ms=2.5,
            color="C0", alpha=0.4, rasterized=True)  # fmt: skip
    ax.axhline(0, color="k", lw=0.7)
    panels.title(ax, "def"[k], "%d phase velocities" % len(error))
    panels.log_ticks(ax, 0.45, 3)
    ax.set(xlabel="Frequency (Hz)", ylim=(-25, 40))
    d = check["difference_percent"]
    print("  %-12s %5d  %5.2f  %5.1f   %+.1f at %.2g Hz" % (name, len(error), np.median(np.abs(error)),
          100 * np.mean(np.abs(error) > 5), d[np.nanargmax(np.abs(d))], f[np.nanargmax(np.abs(d))]))  # fmt: skip
axs[0, 0].set_ylabel("Phase velocity (km/s)")
axs[1, 0].set_ylabel("Error of c (%)")
axs[0, 0].legend(frameon=False, loc="upper right")
fig.savefig(sys.argv[4])
print("figure: %s" % sys.argv[4])
