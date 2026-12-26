"""Vs at the centre of the array against the true model averaged with the averaging kernels.

python compare.py CONFIG
"""

import os
import sys

import h5py
import numpy as np

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import model3d  # noqa: E402  the true model
import truth  # noqa: E402

cfg = api.load_config(sys.argv[1])
with h5py.File(os.path.join(cfg["output_dir"], "5_resolution", "data", "centre_kernels.h5"), "r") as h:
    kernels, depth, node = h["kernels"][:], h["depth_km"][:], h["node_lon_lat"][:]  # [node depth, depth, lon, lat]
    x, y = truth.grid_km(h["lon"][:], h["lat"][:])
x0, y0 = (float(v[0]) for v in truth.grid_km(node[:1], node[1:]))
start = np.loadtxt(os.path.join(cfg["output_dir"], "4_inv", "data", "start_model.csv"), delimiter=",", skiprows=1)

# the true Vs on the nodes: the least-squares fit by the profiles, linear between the nodes, that the inversion uses
z = np.arange(0.0025, start[-1, 0], 0.005)
linear = np.array([np.interp(z, start[:, 0], unit) for unit in np.eye(len(start))]).T
at = np.meshgrid(x, y, indexing="ij")
layers = np.array([model3d.vs(*at, q).ravel() for q in z])
true = np.linalg.lstsq(linear, layers, rcond=None)[0][:-1].reshape(kernels.shape[1:])
# what the inversion can see of it: the starting model plus the true perturbation averaged with the kernel of the node
vs0 = start[:-1, 1]
averaged = vs0 * (1 + np.sum(kernels * (true / vs0[:, None, None] - 1), axis=(1, 2, 3)))
lon, lat, _, values = api.read_model(cfg)
found = values["vs_kms"][np.argmin(np.abs(lon - node[0])), np.argmin(np.abs(lat - node[1])), :-1]
print("Vs (km/s) at the node nearest the centre: depth_km, true, true averaged with the kernel, SWANT")
for row in zip(depth, model3d.vs(x0, y0, depth), averaged, found):
    print("  %4.1f   %5.2f   %5.2f   %5.2f" % row)
