"""The phase velocities of Love waves and the Vsh model against the true ones.

python compare.py CONFIG
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import make_ccfs  # noqa: E402
import truth  # noqa: E402

cfg = api.load_config(sys.argv[1])
error = np.abs(truth.errors(cfg, make_ccfs.love_maps(anisotropic=False))[1])
print(
    "phase velocities: %d, |error| median %.2f %%, 95 %% below %.2f %%" % (error.size, *np.percentile(error, [50, 95]))
)
print("depth_km, correlation, slope")
truth.print_rows(truth.recovery(cfg)[-1])  # with Love waves vs_kms is Vsh
