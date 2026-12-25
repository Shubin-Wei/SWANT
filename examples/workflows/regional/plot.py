"""The figures of the regional example: the phase velocities against the published maps USANT15 (Ekstrom 2017), and the
Vs model with its checkerboard.

    python plot.py CONFIG USANT15 OUT       USANT15: the folder the published maps are kept in; what is missing is
                                            downloaded from the page of their author (0.1 MB per period)
Writes OUT/comparison.png and OUT/model.png.
"""

import gzip
import os
import sys
import time
import urllib.error
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import Delaunay

from swant import api
from swant.geo import km_per_degree
from swant.plotting.style import PERTURBATION, SEIS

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
shape = dict(aspect=km[1] / km[0], xlim=(-112, -107.8), ylim=(39.3, 41.65), xticks=(-112, -110, -108), yticks=(40, 41))


def outline(field, lon, lat):
    """The field [lon, lat] outside the hull of the stations left out of the colours' range only: it is drawn whole."""
    x, y = np.meshgrid(lon, lat, indexing="ij")
    return field[hull.find_simplex(np.c_[x.ravel(), y.ravel()]).reshape(x.shape) >= 0]


fig = plt.figure(figsize=(8.2, 8.8))
top = fig.add_gridspec(1, 2, left=0.08, right=0.98, top=0.965, bottom=0.67, wspace=0.26)
low = fig.add_gridspec(
    2, 3, left=0.08, right=0.91, top=0.585, bottom=0.06, width_ratios=[1, 1, 0.04], hspace=0.16, wspace=0.08
)
ax = fig.add_subplot(top[0])
for i in np.unique(np.char.add(table["sta1"], table["sta2"]), return_inverse=True)[1:]:
    order = np.argsort(i, kind="stable")
    for curve in np.split(table[order], np.flatnonzero(np.diff(i[order])) + 1):
        ax.plot(1 / curve["frequency_hz"], curve["c_kms"], color="0.6", lw=0.4, alpha=0.5)
f = np.unique(table["frequency_hz"])
f = f[[np.sum(table["frequency_hz"] == v) >= 10 for v in f]]
ax.plot(
    1 / f,
    [np.median(table["c_kms"][table["frequency_hz"] == v]) for v in f],
    "k",
    lw=1.8,
    label="SWANT, median of the pairs",
)
ax.plot([], [], color="0.6", lw=0.8, label="SWANT, each pair")
ax.plot(
    PERIODS,
    [compared[p][1] for p in PERIODS],
    "o",
    color="C3",
    ms=6,
    mec="w",
    zorder=5,
    label="USANT15, median of the area",
)
panels.log_ticks(ax, 6, 42)
ax.set_xticks([7, 10, 15, 20, 30, 40], ["7", "10", "15", "20", "30", "40"])
ax.set(xlabel="Period (s)", ylabel="Phase velocity (km/s)", ylim=(2.5, 4))
ax.legend(frameon=False, loc="upper left")
panels.title(ax, "a", "phase velocities")
ax = fig.add_subplot(top[1])
rows = np.array(rows)
for column, color, marker, name in ((2, "k", "o", "pairs"), (6, "C0", "s", "maps, pixel by pixel")):
    x = rows[:, 0] * (0.985 if column == 2 else 1.015)
    ax.errorbar(x, rows[:, column], rows[:, column + 1], color=color, fmt=marker, ms=5, lw=1.2, capsize=2, label=name)
ax.axhline(0, color="k", lw=0.7)
panels.log_ticks(ax, 7, 28)
ax.set_xticks(PERIODS, ["%d" % p for p in PERIODS])
ax.set(xlabel="Period (s)", ylabel="SWANT − USANT15 (%)", ylim=(-4, 4))
ax.legend(frameon=False, loc="upper right", title="median and spread", title_fontsize=8.5)
panels.title(ax, "b", "difference")
for r, p in enumerate(SHOWN):
    v = compared[p][0]
    lon, lat, c = maps[p]
    near = (np.abs(lon + 110) < 3.2) & (np.abs(lat - 40.5) < 2.2)
    x, y = np.unique(lon[near]), np.unique(lat[near])
    theirs = np.full((x.size, y.size), np.nan)
    theirs[np.searchsorted(x, lon[near]), np.searchsorted(y, lat[near])] = c[near]
    lim = np.percentile(np.r_[outline(v, ours.lon, ours.lat), outline(theirs, x, y)], (2, 98))
    for column, (name, a, b, field) in enumerate((("SWANT", ours.lon, ours.lat, v), ("USANT15", x, y, theirs))):
        ax = fig.add_subplot(low[r, column])
        im = ax.pcolormesh(a, b, field.T, cmap=SEIS, vmin=lim[0], vmax=lim[1], shading="gouraud", rasterized=True)
        ax.plot(*stations.T, "^", ms=4, mfc="w", mec="k", mew=0.7)
        ax.set(**shape, xlabel="Longitude (°)" if r else "", ylabel="" if column else "Latitude (°)")
        ax.tick_params(labelleft=column == 0, labelbottom=r == 1)
        panels.title(ax, "cdef"[2 * r + column], "%s, %d s" % (name, p))
    ticks = plt.MultipleLocator((0.1, 0.05)[r])
    fig.colorbar(im, cax=fig.add_subplot(low[r, 2]), extend="both", ticks=ticks, format="%.2f").set_label("c (km/s)")
fig.savefig(os.path.join(out, "comparison.png"))

lon, lat, depth, values = api.read_model(cfg)
board = np.genfromtxt(
    os.path.join(cfg["output_dir"], "5_checker_100km", "data", "model.csv"), delimiter=",", names=True
)
fig = plt.figure(figsize=(8.2, 4.5))
grid = fig.add_gridspec(
    2, 4, left=0.08, right=0.92, top=0.94, bottom=0.1, width_ratios=[1, 1, 1, 0.05], hspace=0.16, wspace=0.1
)
print(
    "Vs in the area of the stations, 2-98 %: "
    + ", ".join(
        "%g km %.2f-%.2f" % (z, *np.percentile(outline(values["vs_kms"][:, :, k], lon, lat), (2, 98)))
        for k, z in enumerate(depth[:-1])
    )
)
for column, z in enumerate(DEPTHS):
    k = int(np.argmin(np.abs(depth - z)))
    v = values["vs_kms"][:, :, k]
    v = 100 * (v / np.median(outline(v, lon, lat)) - 1)
    cells = board[np.isclose(board["depth_km"], depth[k])]
    order = np.lexsort((cells["lat"], cells["lon"]))
    true, found = (cells[name][order].reshape(lon.size, lat.size) for name in ("true_dvs_percent", "dvs_percent"))
    for r, field in enumerate((v, found)):
        ax = fig.add_subplot(grid[r, column])
        im = ax.pcolormesh(lon, lat, field.T, cmap=PERTURBATION, vmin=-10, vmax=10, shading="gouraud", rasterized=True)
        if r:
            ax.contour(lon, lat, true.T, levels=[0], colors="0.3", linewidths=0.7)
        ax.plot(*stations.T, "^", ms=3.5, mfc="none", mec="k", mew=0.6)
        ax.set(**shape, xlabel="Longitude (°)" if r else "", ylabel="" if column else "Latitude (°)")
        ax.set_xticks([-111, -109])
        ax.tick_params(labelleft=column == 0, labelbottom=r == 1)
        panels.title(ax, "abcdef"[3 * r + column], "%s, %g km" % (("Vs", "100 km checkerboard")[r], depth[k]))
fig.colorbar(im, cax=fig.add_subplot(grid[:, 3]), extend="both").set_label("dVs (%)")
fig.savefig(os.path.join(out, "model.png"))
print("figures: %s, %s" % tuple(os.path.join(out, n) for n in ("comparison.png", "model.png")))
