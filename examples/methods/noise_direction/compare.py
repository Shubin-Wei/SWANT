"""The error of the phase velocities against the azimuth of the path, before and after the correction.

python compare.py CONFIG CONFIG_CORRECTED
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import truth  # noqa: E402

CLASSES = ((2, 3), (4.5, 7))  # lengths of the paths in wavelengths
WIDTH = 20  # degrees of azimuth
errors = {name: truth.errors(api.load_config(path)) for name, path in zip(("measured", "corrected"), sys.argv[1:])}
centres = np.arange(WIDTH / 2, 180, WIDTH)
print("median error of c (%) by azimuth of the path, " + ", ".join("%g" % c for c in centres))
for lo, hi in CLASSES:
    for name, (table, error, path) in errors.items():
        waves = path["distance"] * table["frequency_hz"] / table["c_kms"]
        use = (waves >= lo) & (waves < hi)
        bins = (path["azimuth"][use] % 180 // WIDTH).astype(int)
        medians = [np.median(error[use][bins == b]) for b in range(centres.size)]
        print("%g-%g wavelengths, %-9s" % (lo, hi, name), " ".join("%5.2f" % v for v in medians),
              " median |error| %.2f, %d values" % (np.median(np.abs(error[use])), use.sum()))  # fmt: skip
