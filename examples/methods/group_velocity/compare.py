"""The models from phase velocities, group velocities and both against the true one.

python compare.py CONFIG_PHASE CONFIG_GROUP CONFIG_BOTH
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import truth  # noqa: E402

for name, path in zip(("phase", "group", "both"), sys.argv[1:]):
    cfg = api.load_config(path)
    residual = np.genfromtxt(os.path.join(cfg["output_dir"], "4_inv", "data", "residuals.csv"), delimiter=",", names=True,
                             dtype=None, encoding="utf-8")  # fmt: skip
    print("%s: %d travel times; depth_km, correlation, slope" % (name, residual["travel_times"].sum()))
    truth.print_rows(truth.recovery(cfg)[-1])
