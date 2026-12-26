"""The results of the examples against the truth: phase velocities of the quick array, models against model3d.py."""

import os

import arrays
import make_ccfs
import model3d
import modes
import numpy as np

from swant import api


def errors(cfg, maps=None):
    """Every accepted phase velocity of swant disp against the truth, the average along the straight path through the maps
    of true velocities (default: those of Rayleigh waves) -> (rows of dispersion.csv, error in percent, dict of distance
    (km) and azimuth (degrees) of the paths)."""
    table = api.read_dispersion(cfg)
    table = table[np.isfinite(table["c_kms"])]
    at = {"SY." + name: p for p, name in zip(*arrays.stations("quick"))}
    a, b = (np.array([at[s] for s in table[k]]) for k in ("sta1", "sta2"))
    maps = maps or dict(np.load(os.path.join(modes.HERE, "maps_3d.npz")))
    time, _, distance = make_ccfs.path_times(a, b, maps, 0)
    lf = np.log(maps["freqs"])
    c = np.array([np.interp(np.log(f), lf, d / t) for f, d, t in zip(table["frequency_hz"], distance, time)])
    path = dict(distance=distance, azimuth=np.degrees(np.arctan2(*(b - a).T)) % 360)
    return table, 100 * (table["c_kms"] / c - 1), path


def grid_km(lon, lat):
    """The axes of a model in km east and north of the centre of the array."""
    x = arrays.to_xy(lon, np.full(len(lon), arrays.LAT0))[:, 0]
    return x, arrays.to_xy(np.full(len(lat), arrays.LON0), lat)[:, 1]


def percent(v, x, y, depth, data):
    """The recovered values v [x, y, depth] in percent of the median at their depth over the nodes with data (DWS > 0)
    outside the structures (less than 1 % true anomaly): the velocity the true perturbations are relative to, as the
    inversion recovers it.  The median of all nodes is lowered by the basin, which would show the ground beside it as
    fast; the fixed half-space, which has no data, is left out: [x, y, depth - 1]."""
    v, data = v[:, :, :-1], data[:, :, :-1]
    outside = np.abs(model3d.anomaly(*np.meshgrid(x, y, depth[:-1], indexing="ij"))) < 0.01
    return 100 * (v / np.nanmedian(np.where(outside & data, v, np.nan), axis=(0, 1)) - 1)


def fit(true, found, use):
    """Correlation of the recovered with the true values at the nodes use, and the slope (the share of the amplitude
    recovered); NaN where there is nothing to recover."""
    t, f = true[use], found[use]
    if np.std(t) < 0.5:
        return np.nan, np.nan
    return np.corrcoef(t, f)[0, 1], np.polyfit(t, f, 1)[0]


def recovery(cfg):
    """The model of swant inv against the true one -> (x, y, depth, the perturbation found (%) [x, y, depth], rows
    [depth, correlation, slope] of the depths with structures)."""
    lon, lat, depth, values = api.read_model(cfg)
    x, y = grid_km(lon, lat)
    data = values["dws"] > 0
    found = percent(values["vs_kms"], x, y, depth, data)
    at = np.meshgrid(x, y, indexing="ij")
    rows = [(z, *fit(100 * model3d.anomaly(*at, z), found[:, :, k], data[:, :, k])) for k, z in enumerate(depth[:-1])]
    return x, y, depth, found, np.array([r for r in rows if np.isfinite(r[1])])


def print_rows(rows):
    print("\n".join("  %4.1f   %5.2f   %5.2f" % tuple(r) for r in rows))
