"""Vsh/Vsv of the joint inversion against the true one, in the two anisotropic areas and outside them.

python compare.py CONFIG_RAYLEIGH
"""

import os
import sys

import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import model3d  # noqa: E402  the true model
import truth  # noqa: E402

lon, lat, depth, values = api.read_model(api.load_config(sys.argv[1]), joint=True)
found = values["vsh_vsv"]
both = np.minimum(values["dws_rayleigh"], values["dws_love"]) > 0
at = np.meshgrid(*truth.grid_km(lon, lat), indexing="ij")
inside = np.max(np.abs(at), axis=0) <= np.abs(arrays.stations("quick")[0]).max()
distance = [np.hypot(at[0] - a[0], at[1] - a[1]) for a in model3d.AREAS]
areas = [d < model3d.AREA_RADIUS - 0.4 for d in distance]
areas.append(inside & (np.minimum(*distance) > model3d.AREA_RADIUS + 0.4))
places = [[v[area].mean() for v in at] for area in areas[:2]] + [(9.0, 9.0)]  # a point well inside each
fine = np.linspace(0, depth[-2], 400)
rows = [depth[:-1]]
for area, place in zip(areas, places):
    rows.append(np.interp(depth[:-1], fine, model3d.gamma(*place, fine)))
    rows.append([np.median(found[:, :, k][area & both[:, :, k]]) for k in range(len(depth) - 1)])
print("Vsh/Vsv, medians: depth_km; true and recovered in the area above 1, in the area below 1, outside")
for row in zip(*rows):
    print("  %4.2f   %5.3f %5.3f   %5.3f %5.3f   %5.3f %5.3f" % row)
