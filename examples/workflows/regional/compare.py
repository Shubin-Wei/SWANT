"""The phase velocities of the regional example against the published maps USANT15 (Ekstrom 2017).

python compare.py CONFIG USANT15       USANT15: the folder the published maps are kept in; what is missing is downloaded
                                       from the page of their author (0.1 MB per period)
"""

import gzip
import os
import sys
import time
import urllib.error
import urllib.request

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import Delaunay

from swant import api

URL = "https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/"
PERIODS = 8, 10, 12, 15, 20, 25  # s
config, folder = sys.argv[1:]
cfg = api.load_config(config)


def published(period):
    """The phase-velocity map of Rayleigh waves at the period (s): longitude, latitude and c (km/s) of the pixels."""
    name = "R%02d_USANT15.pix.gz" % period
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        for attempt in range(5):  # the server closes some connections at once
            try:
                with urllib.request.urlopen(URL + name, timeout=60) as page:
                    data = page.read()
                break
            except urllib.error.URLError as error:
                print("%s: %s" % (name, error.reason))
                time.sleep(5)
        else:
            sys.exit("no connection to %s: run the last command of run.sh again later" % URL)
        with open(path, "wb") as fh:
            fh.write(data)
    with gzip.open(path, "rt") as fh:
        lines = fh.read().splitlines()
    mean = next(float(line.split(":")[1]) for line in lines if line.startswith("#PVELREF"))
    lat, lon, _, percent = np.array([line.split()[:4] for line in lines if line.strip() and line[0] != "#"], float).T
    # the latitudes are geocentric; ours are those of the ellipsoid
    lat = np.degrees(np.arctan(np.tan(np.radians(lat)) / (1 - 1 / 298.257223563) ** 2))
    return np.where(lon > 180, lon - 360, lon), lat, mean * (1 + percent / 100)


def spread(x):
    return 1.4826 * np.median(np.abs(x - np.median(x)))


_, _, pairs, _, _ = api.read_correlations(cfg)
place = {s: (x, y) for k in "12" for s, x, y in zip(pairs["sta" + k], pairs["lon" + k], pairs["lat" + k])}
stations = np.array(list(place.values()))
hull = Delaunay(stations)
maps = {p: published(p) for p in PERIODS}
at = {}  # the published maps as functions of longitude and latitude
for p, (lon, lat, c) in maps.items():
    x, y = np.unique(lon), np.unique(lat)
    grid = np.full((x.size, y.size), np.nan)
    grid[np.searchsorted(x, lon), np.searchsorted(y, lat)] = c
    at[p] = RegularGridInterpolator((x, y), grid)

print(
    "SWANT / USANT15 - 1 (%): period; pairs: number, median, spread, correlation; map: pixels, median, spread, correlation"
)
table = api.read_dispersion(cfg)
table = table[np.isfinite(table["c_kms"])]
ours = api.read_maps(cfg, "phase")
spreads = []
along = np.linspace(0, 1, 101)[:, None]
for p in PERIODS:
    near = np.unique(table["frequency_hz"])
    near = near[np.argmin(np.abs(np.log(near * p)))]
    at_p = table[table["frequency_hz"] == near]
    ends = [np.array([place[s] for s in at_p[k]]) for k in ("sta1", "sta2")]
    # USANT15 averaged along the path, at the measured frequency (between its periods)
    q = [k for k in PERIODS if k <= 1 / near * 1.001][-1:] + [k for k in PERIODS if k > 1 / near * 1.001][:1]
    slow = np.array([[np.mean(1 / at[k](a + along * (b - a))) for a, b in zip(*ends)] for k in q])
    w = np.log(1 / near / q[0]) / np.log(q[1] / q[0]) if len(q) == 2 else 0.0
    path = 1 / ((1 - w) * slow[0] + w * slow[-1])
    difference = 100 * (at_p["c_kms"] / path - 1)
    row = [p, len(path), np.median(difference), spread(difference), np.corrcoef(path, at_p["c_kms"])[0, 1]]
    lon, lat, c = maps[p]
    inside = hull.find_simplex(np.c_[lon, lat]) >= 0
    lon, lat, c = lon[inside], lat[inside], c[inside]
    k = min(max(np.searchsorted(ours.period, p * 0.999), 1), len(ours.period) - 1)  # ours, between its periods
    w = np.log(p / ours.period[k - 1]) / np.log(ours.period[k] / ours.period[k - 1])
    v = (1 - w) * ours.values["v_kms"][:, :, k - 1] + w * ours.values["v_kms"][:, :, k]
    mine = RegularGridInterpolator((ours.lon, ours.lat), v)(np.c_[lon, lat])
    difference = 100 * (mine / c - 1)
    row += [len(c), np.median(difference), spread(difference), np.corrcoef(mine, c)[0, 1]]
    print("  %2d s   %4d %6.2f %5.2f %5.2f   %4d %6.2f %5.2f %5.2f" % tuple(row))
    spreads.append((p, np.std(100 * mine / np.mean(mine)), np.std(100 * c / np.mean(c))))
print("spread of the velocities over the pixels (%), SWANT and USANT15:",
      ", ".join("%d s %.1f %.1f" % s for s in spreads))  # fmt: skip

lon, lat, depth, values = api.read_model(cfg)
inside = hull.find_simplex(np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1)) >= 0
print("Vs in the area of the stations, 2-98 %: " + ", ".join("%g km %.2f-%.2f" % (
    z, *np.percentile(values["vs_kms"][:, :, k][inside], (2, 98))) for k, z in enumerate(depth[:-1])))  # fmt: skip
