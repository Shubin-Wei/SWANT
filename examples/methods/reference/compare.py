"""The errors of the phase velocities measured with three reference curves, and what the check of each curve finds.

python compare.py CONFIG_QUICK CONFIG_WRONG CONFIG_MODEL
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import truth  # noqa: E402

print(
    "reference, phase velocities, median |error| (%), share off by more than 5 % (%), largest difference in the check (%)"
)
for name, path in zip(("F-J spectrum", "Wrong curve", "1-D model"), sys.argv[1:]):
    cfg = api.load_config(path)
    check = np.genfromtxt(
        os.path.join(cfg["output_dir"], "3_disp", "data", "reference_check.csv"), delimiter=",", names=True
    )
    error = np.abs(truth.errors(cfg)[1])
    worst = check[np.nanargmax(np.abs(check["difference_percent"]))]
    print("  %-12s %5d  %5.2f  %5.1f   %+.1f at %.2g Hz" % (name, len(error), np.median(error),
          100 * np.mean(error > 5), worst["difference_percent"], worst["frequency_hz"]))  # fmt: skip
