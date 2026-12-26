"""The figures of the regional example: the phase velocities against the published maps USANT15 (Ekstrom 2017), and the
Vs model with its checkerboard.

    python plot.py CONFIG USANT15 OUT       USANT15: the folder the published maps are kept in; what is missing is
                                            downloaded from the page of their author (0.1 MB per period)
Writes OUT/comparison.png, OUT/comparison_maps.png and OUT/model.png.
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
from swant.geo import km_per_degree
from swant.plotting.style import (
    BLUE,
    CHANGE,
    GREY,
    INK,
    RED,
    VELOCITY,
    change_range,
    colorbar,
    degree_axes,
    map_panel,
    sheet,
    title,
    velocity_range,
)  # fmt: skip

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import panels  # noqa: E402

URL = "https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/"
PERIODS = 8, 10, 12, 15, 20, 25  # s
SHOWN = 10, 20  # s, the maps drawn
DEPTHS = 5, 15, 30  # km, nodes of the model
config, folder, out = sys.argv[1:]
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
rows, compared = [], {}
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
    rows.append([*row, len(c), np.median(difference), spread(difference), np.corrcoef(mine, c)[0, 1]])
    print("  %2d s   %4d %6.2f %5.2f %5.2f   %4d %6.2f %5.2f %5.2f" % tuple(rows[-1]))
    compared[p] = v, np.median(c), np.std(100 * mine / np.mean(mine)), np.std(100 * c / np.mean(c))
print("spread of the velocities over the pixels (%), SWANT and USANT15:",
      ", ".join("%d s %.1f %.1f" % (p, *v[2:]) for p, v in compared.items()))  # fmt: skip

km = km_per_degree(stations[:, 1].mean())
area = -112, -107.8, 39.3, 41.65
shape = (area[3] - area[2]) * km[1] / ((area[1] - area[0]) * km[0])


def inside_hull(field, lon, lat):
    """The values of the field [lon, lat] between the stations, for the range of the colours: it is drawn whole."""
    x, y = np.meshgrid(lon, lat, indexing="ij")
    return field[hull.find_simplex(np.c_[x.ravel(), y.ravel()]).reshape(x.shape) >= 0]


fig, axs, _ = sheet(1, 2, 0.85, gap=0.72)
ax = axs[0, 0]
for i in np.unique(np.char.add(table["sta1"], table["sta2"]), return_inverse=True)[1:]:
    order = np.argsort(i, kind="stable")
    for curve in np.split(table[order], np.flatnonzero(np.diff(i[order])) + 1):
        ax.plot(1 / curve["frequency_hz"], curve["c_kms"], color=GREY, lw=0.4, alpha=0.5)
f = np.unique(table["frequency_hz"])
f = f[[np.sum(table["frequency_hz"] == v) >= 10 for v in f]]
ax.plot(
    1 / f,
    [np.median(table["c_kms"][table["frequency_hz"] == v]) for v in f],
    color=INK,
    lw=1.8,
    label="SWANT, median",
)
ax.plot([], [], color=GREY, lw=0.8, label="SWANT, each pair")
ax.plot(
    PERIODS,
    [compared[p][1] for p in PERIODS],
    "o",
    color=RED,
    ms=6,
    mec="w",
    zorder=5,
    label="USANT15, median",
)
panels.log_ticks(ax, 6, 42)
ax.set_xticks([7, 10, 15, 20, 30, 40], ["7", "10", "15", "20", "30", "40"])
ax.set(xlabel="Period (s)", ylabel="Phase velocity (km/s)", ylim=(2.5, 4))
ax.legend(loc="upper left")
title(ax, "a", "Phase velocities")
ax = axs[0, 1]
rows = np.array(rows)
for column, color, marker, name in ((2, INK, "o", "pairs"), (6, BLUE, "s", "maps, pixel by pixel")):
    x = rows[:, 0] * (0.985 if column == 2 else 1.015)
    ax.errorbar(x, rows[:, column], rows[:, column + 1], color=color, fmt=marker, ms=5, lw=1.2, capsize=2, label=name)
ax.axhline(0, color=INK, lw=0.7)
panels.log_ticks(ax, 7, 28)
ax.set_xticks(PERIODS, ["%d" % p for p in PERIODS])
ax.set(xlabel="Period (s)", ylabel="SWANT − USANT15 (%)", ylim=(-4, 4))
ax.legend(loc="upper right", title="median and spread")
title(ax, "b", "Difference")
panels.save(fig, os.path.join(out, "comparison.png"))

fig, axs, bars = sheet(2, 3, shape, bars=(1, 2), left=0.45, bottom=0.27)
for r, p in enumerate(SHOWN):
    v = compared[p][0]
    lon, lat, c = maps[p]
    near = (np.abs(lon + 110) < 3.2) & (np.abs(lat - 40.5) < 2.2)
    x, y = np.unique(lon[near]), np.unique(lat[near])
    theirs = np.full((x.size, y.size), np.nan)
    theirs[np.searchsorted(x, lon[near]), np.searchsorted(y, lat[near])] = c[near]
    fine = np.meshgrid(ours.lon, ours.lat, indexing="ij")
    apart = 100 * (v / RegularGridInterpolator((x, y), theirs, bounds_error=False, fill_value=None)(tuple(fine)) - 1)
    lim = velocity_range(inside_hull(v, ours.lon, ours.lat), inside_hull(theirs, x, y))
    fields = (("USANT15", x, y, theirs), ("SWANT", ours.lon, ours.lat, v), ("Difference", ours.lon, ours.lat, apart))
    for column, (name, a, b, field) in enumerate(fields):
        ax = axs[r, column]
        if column == 2:
            lim = change_range(inside_hull(apart, ours.lon, ours.lat))
        im = map_panel(ax, a, b, field, CHANGE if column == 2 else VELOCITY, lim, stations, area)
        degree_axes(ax, r == 1, column == 0)
        title(ax, "abcdef"[3 * r + column], "%s, %d s" % (name, p))
        if column:
            colorbar(im, bars[r, column - 1], "Difference (%)" if column == 2 else "c (km/s)")
panels.save(fig, os.path.join(out, "comparison_maps.png"))

lon, lat, depth, values = api.read_model(cfg)
board = np.genfromtxt(
    os.path.join(cfg["output_dir"], "5_checker_100km", "data", "model.csv"), delimiter=",", names=True
)
fig, axs, bar = sheet(2, 3, shape, foot=True, left=0.45)
print(
    "Vs in the area of the stations, 2-98 %: "
    + ", ".join(
        "%g km %.2f-%.2f" % (z, *np.percentile(inside_hull(values["vs_kms"][:, :, k], lon, lat), (2, 98)))
        for k, z in enumerate(depth[:-1])
    )
)
for column, z in enumerate(DEPTHS):
    k = int(np.argmin(np.abs(depth - z)))
    v = values["vs_kms"][:, :, k]
    v = 100 * (v / np.median(inside_hull(v, lon, lat)) - 1)
    cells = board[np.isclose(board["depth_km"], depth[k])]
    order = np.lexsort((cells["lat"], cells["lon"]))
    true, found = (cells[name][order].reshape(lon.size, lat.size) for name in ("true_dvs_percent", "dvs_percent"))
    for r, field in enumerate((v, found)):
        ax = axs[r, column]
        im = map_panel(ax, lon, lat, field, CHANGE, (-10, 10), stations, area)
        if r:
            ax.contour(lon, lat, true.T, levels=[0], colors=INK, linewidths=0.6)
        degree_axes(ax, r == 1, column == 0)
        title(ax, "abcdef"[3 * r + column], "%s, %g km" % (("Vs", "Checkerboard")[r], depth[k]))
colorbar(im, bar, "Change of Vs (%)")
panels.save(fig, os.path.join(out, "model.png"))
