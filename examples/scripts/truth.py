"""The true phase velocities of the pairs of the quick array in the model with structures, for the plots."""

import os

import arrays
import make_ccfs
import modes
import numpy as np

from swant import api


def errors(cfg):
    """Every accepted phase velocity of swant disp against the truth, the average along the straight path -> (rows of
    dispersion.csv, error in percent, dict of distance (km) and azimuth (degrees) of the paths)."""
    table = api.read_dispersion(cfg)
    table = table[np.isfinite(table["c_kms"])]
    at = {"SY." + name: p for p, name in zip(*arrays.stations("quick"))}
    a, b = (np.array([at[s] for s in table[k]]) for k in ("sta1", "sta2"))
    maps = dict(np.load(os.path.join(modes.HERE, "maps_3d.npz")))
    time, _, distance = make_ccfs.path_times(a, b, maps, 0)
    lf = np.log(maps["freqs"])
    c = np.array([np.interp(np.log(f), lf, d / t) for f, d, t in zip(table["frequency_hz"], distance, time)])
    path = dict(distance=distance, azimuth=np.degrees(np.arctan2(*(b - a).T)) % 360)
    return table, 100 * (table["c_kms"] / c - 1), path
