"""The figure of the reference example: the check of three reference curves against the measured group velocities, and
the errors of the phase velocities measured with each.

    python plot.py CONFIG_QUICK CONFIG_WRONG CONFIG_MODEL OUT.png
"""

import os
import sys

import numpy as np

from swant import api
from swant.plotting.style import BLUE, INK, RED, sheet, title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import panels  # noqa: E402
import truth  # noqa: E402

NAMES = "F-J spectrum", "Wrong curve", "1-D model"
fig, axs, _ = sheet(2, 3, 0.95)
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
    panels.log_ticks(ax, 0.45, 3)
    ax.set(xlim=(0.45, 3), ylim=(0.8, 3.6))
    ax.fill_between(f, group * (1 - limit), group * (1 + limit), color="0.87", lw=0, label="difference allowed")
    ax.plot(f, group, color=INK, lw=1.6, label="from the group velocities")
    ref = api.read_reference(cfg)
    ax.plot(ref["frequency_hz"], ref["c_ref_kms"], color=RED, lw=1.6, label="reference")
    title(ax, "abc"[k], name)
    table, error, _ = truth.errors(cfg)
    ax = axs[1, k]
    ax.plot(table["frequency_hz"] * 1.012 ** np.random.default_rng(0).uniform(-1, 1, len(error)), error, ".", ms=2.5,
            color=BLUE, mew=0, alpha=0.4, rasterized=True)  # fmt: skip
    ax.axhline(0, color=INK, lw=0.7)
    title(ax, "def"[k], "%d values" % len(error))
    panels.log_ticks(ax, 0.45, 3)
    ax.set(xlim=(0.45, 3), xlabel="Frequency (Hz)", ylim=(-25, 40))
    for ax in axs[:, k]:
        ax.tick_params(labelbottom=ax is axs[1, k], labelleft=k == 0)
    d = check["difference_percent"]
    print("  %-12s %5d  %5.2f  %5.1f   %+.1f at %.2g Hz" % (name, len(error), np.median(np.abs(error)),
          100 * np.mean(np.abs(error) > 5), d[np.nanargmax(np.abs(d))], f[np.nanargmax(np.abs(d))]))  # fmt: skip
axs[0, 0].set_ylabel("Phase velocity (km/s)")
axs[1, 0].set_ylabel("Error of c (%)")
axs[0, 0].legend(loc="upper right")
panels.save(fig, sys.argv[4])
