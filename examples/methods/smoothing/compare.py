"""The models with three weights against the true one, and the 3 km checkerboard with the travel times of rays and of
waves.

python compare.py CONFIG CONFIG_LIGHT CONFIG_HEAVY
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import truth  # noqa: E402

cfg, light, heavy = (api.load_config(path) for path in sys.argv[1:])
for c in (light, cfg, heavy):
    print("weight %g; depth_km, correlation, slope" % c["inv"]["weight"])
    truth.print_rows(truth.recovery(c)[-1])
print("3 km checkerboard; depth_km, correlation and slope with rays, with waves")
rays, waves = (np.genfromtxt(os.path.join(cfg["output_dir"], folder, "data", "recovery.csv"), delimiter=",", names=True)
               for folder in ("5_checker_3km", "5_checker_3km_waves"))  # fmt: skip
for row in zip(rays["depth_km"], rays["correlation"], rays["slope"], waves["correlation"], waves["slope"]):
    print("  %4.1f   %5.2f %5.2f   %5.2f %5.2f" % row)
