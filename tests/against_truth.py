"""The model of swant inv for an array of swant example against the true one, under the stations.

python tests/against_truth.py CONFIG [--least R]

For every depth the correlation, and the median difference (%).  --least: fails when a correlation down to 2 km is below R.
"""

import argparse

import numpy as np
from scipy.spatial import Delaunay

from swant import api, config, example, stations
from swant.example_model import vs


def rows(cfg):
    lon, lat, depth, values = api.read_model(cfg)
    x, y = np.meshgrid(example.km(lon, 0)[0], example.km(0, lat)[1], indexing="ij")
    places = stations.read_table(cfg["data"]["station_file"]).values()
    array = Delaunay(np.c_[example.km([s["lon"] for s in places], [s["lat"] for s in places])])
    under = array.find_simplex(np.stack([x, y], axis=-1)) >= 0
    between = np.r_[0, 0.5 * (depth[1:] + depth[:-1])]
    for k, z in enumerate(depth[:-1]):  # a node stands for the ground as far as halfway to the next ones
        true = vs(x[..., None], y[..., None], np.linspace(between[k], between[k + 1], 9)).mean(axis=-1)[under]
        found = values["vs_kms"][:, :, k][under]
        yield z, np.corrcoef(true, found)[0, 1], np.median(100 * (found / true - 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--least", type=float, default=-1)
    a = ap.parse_args()
    found = list(rows(config.load(a.config)))
    print("depth (km)  correlation  median difference (%)")
    for row in found:
        print("%10g  %11.2f  %21.1f" % row)
    if min(r for z, r, _ in found if z <= 2) < a.least:
        raise SystemExit("a correlation is below %g" % a.least)
