"""The place where swant sources puts the source, and the errors of the phase velocities without and with it.

python compare.py CONFIG_QUICK CONFIG EAST NORTH SHARE       the last three: the true source
"""

import csv
import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import truth  # noqa: E402

quick, config = (api.load_config(path) for path in sys.argv[1:3])
east, north = (float(v) for v in sys.argv[3:5])
with open(os.path.join(config["output_dir"], "5_sources", "data", "sources.csv")) as fh:
    sources = list(csv.DictReader(fh))
for s in sources:
    if s["lon"]:  # empty when only the direction is known
        x, y = arrays.to_xy(np.array([float(s["lon"])]), np.array([float(s["lat"])]))[0]
        print("found %.2f km east, %.2f km north, %.2f km from the true place; ratio %s, limit %s"
              % (x, y, np.hypot(x - east, y - north), s["ratio"], s["limit"]))  # fmt: skip
        print("paths disturbed: %s of %s" % (s["paths_affected"], s["paths"]))
for cfg, name in ((quick, "without the source"), (config, "with the source")):
    error = np.abs(truth.errors(cfg)[1])
    print("%s: %d phase velocities, median |error| %.2f %%, 95 %% below %.1f %%"
          % (name, error.size, *np.percentile(error, [50, 95])))  # fmt: skip
