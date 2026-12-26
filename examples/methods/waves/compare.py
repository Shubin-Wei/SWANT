"""The two small bodies as rays and as waves recover them, and the delays behind them.

python compare.py CONFIG_RAYS CONFIG_WAVES TIMES.csv
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import truth  # noqa: E402
from make_correlations import BODIES, BOTTOM, SLOWER, inside  # noqa: E402

from swant import api  # noqa: E402

for name, path in zip(("rays", "waves"), sys.argv[1:3]):
    lon, lat, depth, values = api.read_model(api.load_config(path))
    at = np.meshgrid(*truth.grid_km(lon, lat), indexing="ij")
    # percent of the median outside the bodies, over the area of the stations
    outside = (inside(*at) == 0) & (np.hypot(*at) < np.hypot(*arrays.stations("quick")[0].T).max())
    v = values["vs_kms"]
    found = 100 * (v / np.median(v[outside], axis=0) - 1)
    # the mean over the inner half of each body
    core = [found[np.hypot(at[0] - a, at[1] - b) < 0.35 * d].mean(axis=0) for a, b, d in BODIES]
    print("%s: mean dVs in the bodies of %g and %g km (%%; true %g down to %g km)"
          % (name, BODIES[0][2], BODIES[1][2], -100 * SLOWER, BOTTOM))  # fmt: skip
    print("\n".join("  %4.1f km  %6.1f  %6.1f" % (z, *c) for z, *c in zip(depth[:-1], *core) if z < 2))
    rest = found[outside, :-1]
    print("  spread outside the bodies: " + ", ".join("%.1f" % s for s in rest.std(axis=0)[depth[:-1] < 2]))
times = np.genfromtxt(sys.argv[3], delimiter=",", names=True)
for _, _, size in BODIES:
    t = times[times["diameter_km"] == size]
    print("%g km: delay of the wave / delay of the ray at wavelengths" % size,
          ", ".join("%.1f km %.2f" % v for v in zip(t["wavelength_km"][::3], t["delay_of_wave_over_ray"][::3])))  # fmt: skip
