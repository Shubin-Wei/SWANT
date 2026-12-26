"""The phase velocities read with the right and with the wrong convention against the true ones.

python compare.py CONFIG_QUICK CONFIG_RIGHT CONFIG_WRONG
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import truth  # noqa: E402

print("number of phase velocities, median error (%), median |error| (%)")
for name, path in zip(("from the records", "files, minus_dC/dt (right)", "files, dC/dt (wrong)"), sys.argv[1:]):
    error = truth.errors(api.load_config(path))[1]
    print("  %-28s %5d  %6.2f  %5.2f" % (name, len(error), np.median(error), np.median(np.abs(error))))
