"""The phase-velocity maps of the quick example against the true ones.

python compare.py CONFIG
"""

import os
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import modes  # noqa: E402
import truth  # noqa: E402

lon, lat, period, values = api.read_maps(api.load_config(sys.argv[1]), "phase")
at = np.meshgrid(*truth.grid_km(lon, lat), indexing="ij")
inside = np.max(np.abs(at), axis=0) <= np.abs(arrays.stations("quick")[0]).max()
maps = np.load(os.path.join(modes.HERE, "maps_3d.npz"))
true = RegularGridInterpolator((np.log(maps["freqs"]), maps["x"], maps["x"]), maps["c"][0])


def change(v, outside):
    """v in percent of its median outside the structures, as truth.percent."""
    return 100 * (v / np.median(v[outside]) - 1)


print("period_s, correlation and slope of the recovered on the true dc")
for k, p in enumerate(period):
    c = true((np.log(1 / p), *at))
    layered = np.interp(np.log(1 / p), np.log(maps["freqs"]), maps["bg_c"][0])
    outside = inside & (np.abs(c / layered - 1) < 0.01)
    print(
        "  %5.2f   %5.2f   %5.2f"
        % (p, *truth.fit(*(change(v, outside) for v in (c, values["v_kms"][:, :, k])), inside))
    )
