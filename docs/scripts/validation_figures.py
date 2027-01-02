"""The figures and the numbers of the page on validation.

    python docs/scripts/validation_figures.py RUNS PUBLISHED OUT [NAME ...]

RUNS holds the configurations of the runs: dense.yaml and yellowstone.yaml of the tutorials (swant maps done for the
second), joint.yaml (synthetic correlations over anisotropic ground), alaska.yaml (186 stations, swant azimuthal) and
tibet.yaml with tibet_love.yaml (the correlations of doi:10.5281/zenodo.18767697, swant joint).  PUBLISHED holds the
published results: the maps R??_USANT15.pix.gz, AK_Ray_azimap_8_85s_update.txt of Liu et al. (2022), and Model_Vs and
Model_RA of Wang et al. (2026).  OUT keeps the figures as PDF and PNG; docs/figures/validation gets them as SVG.
"""

import gzip
import sys
from pathlib import Path

import compare as C
import numpy as np
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy.spatial import Delaunay

from swant import api, example, example_model
from swant.inversion.project import grid_model
from swant.inversion.run import read_table
from swant.plotting import colours, inv_figures
from swant.plotting import maps as M
from swant.plotting.axes import segments

RUNS, PUBLISHED, OUT = (Path(p).resolve() for p in sys.argv[1:4])
DEPTH_SHIFT = 5.0  # km, added to the depths of the published model of southern Tibet, which count from sea level


def show(text, rows):
    print(text)
    for row in rows:
        print("  " + "  ".join("%7.2f" % v for v in row))


def spread(d):
    return 1.4826 * np.median(np.abs(d - np.median(d)))


def nodes(lon, lat):
    return np.meshgrid(lon, lat, indexing="ij")


def between(places, lon, lat):
    """Which nodes lie between the stations [lon, lat]."""
    hull = Delaunay([(s["lon"], s["lat"]) for s in places.values()])
    return hull.find_simplex(np.stack(nodes(lon, lat), axis=-1)) >= 0


def limits(grids, places, step=0.05):
    """The range of the colours for several grids between the stations."""
    ring = M.hull_ring([s["lon"] for s in places.values()], [s["lat"] for s in places.values()])
    lo, hi = np.nanpercentile(np.concatenate([np.ravel(M.image(*g, ring)) for g in grids]), (1, 99))
    return np.floor(lo / step) * step, np.ceil(hi / step) * step


def dense():
    """Vs of the dense array of swant example against its true model, averaged over the same depths."""
    cfg, places = C.run(RUNS / "dense.yaml")
    lon, lat, depth, values = api.read_model(cfg)
    middle = np.r_[0, 0.5 * (depth[1:] + depth[:-1])]  # the value of a node holds from one to the next
    use, rows, table = between(places, lon, lat), [], []

    def true(a, b, k):
        x, y = example.km(a, b)
        z = np.linspace(middle[k], middle[k + 1], 9)
        return example_model.vs(x[..., None], y[..., None], z).mean(-1)

    for k, d in enumerate(depth[:-1]):
        t, v = true(*nodes(lon, lat), k), values["vs_kms"][:, :, k]
        apart = 100 * (v[use] / t[use] - 1)
        table.append((d, np.corrcoef(t[use], v[use])[0, 1], np.median(apart), spread(apart)))
        if np.isclose(d, (0.4, 1.0, 2.0)).any():
            rows.append(C.Row("%g km" % d, lambda a, b, k=k: true(a, b, k), (lon, lat, v), colours.VELOCITY,
                              limits([(lon, lat, t), (lon, lat, v)], places, 0.1), "Vs (km/s)", relative=True))  # fmt: skip
    show("dense: depth, correlation, difference median and spread (%)", table)
    return cfg, rows, places


def two_areas(lon, lat, z):
    """Vsh/Vsv - 1 (%) of the true model of joint at depth z (km)."""
    edge = lambda d, w: 0.5 * (1 - np.sin(np.pi * np.clip(d / w, -0.5, 0.5)))  # noqa: E731  1 inside, 0 outside
    x, y = example.km(lon, lat)
    areas = ((-2.8, -2.2, 10), (2.8, 2.0, -10))  # centre east and north (km), percent; 2.6 km in radius, 1 km deep
    return sum(a * edge(np.hypot(x - p, y - q) - 2.6, 0.4) * edge(z - 1, 0.2) for p, q, a in areas)


def joint():
    """Vsh/Vsv over ground with two areas of radial anisotropy, from the surface to 1 km."""
    cfg, places = C.run(RUNS / "joint.yaml")
    lon, lat, depth, values = api.read_model(cfg, joint=True)
    rows = []
    for z in (0.2, 0.5, 0.75):
        k = int(np.argmin(np.abs(depth - z)))
        rows.append(C.Row("%g km" % depth[k], lambda a, b, z=depth[k]: two_areas(a, b, z),
                          (lon, lat, 100 * (values["vsh_vsv"][:, :, k] - 1)), colours.ANISOTROPY, (-10, 10),
                          "Vsh/Vsv - 1 (%)", (-10, 10)))  # fmt: skip
    return cfg, rows, places


def usant15():
    """Phase velocities along the paths and maps against USANT15 (Ekstroem 2017)."""
    cfg, places = C.run(RUNS / "yellowstone.yaml")
    ours, d = api.read_maps(cfg, "phase"), read_table(C.result(cfg, "3_disp", "dispersion.csv"), ("sta1", "sta2"))
    use, rows, paths, maps = between(places, ours.lon, ours.lat), [], [], []
    for p in (8, 10, 12, 15, 20, 25):
        x, y, c = usant15_map(p)
        theirs = RegularGridInterpolator((x, y), c)
        one, c_ours = at_period(d[np.isfinite(d["c_kms"])], p)
        t = np.linspace(0, 1, 101)[:, None]
        along = theirs((one["lon1"] + t * (one["lon2"] - one["lon1"]), one["lat1"] + t * (one["lat2"] - one["lat1"])))
        apart = 100 * (c_ours * np.trapezoid(1 / along, axis=0, dx=0.01) - 1)
        paths.append((p, len(one), np.median(apart), spread(apart)))
        k = min(max(np.searchsorted(ours.period, p * 0.999), 1), len(ours.period) - 1)  # ours, between its periods
        w = np.log(p / ours.period[k - 1]) / np.log(ours.period[k] / ours.period[k - 1])
        if not 0 <= w <= 1:
            continue
        v = (1 - w) * ours.values["v_kms"][:, :, k - 1] + w * ours.values["v_kms"][:, :, k]
        a, b = theirs(nodes(ours.lon, ours.lat))[use], v[use]
        good = np.isfinite(b)
        a, b = a[good], b[good]
        maps.append((p, np.median(100 * (b / a - 1)), spread(100 * (b / a - 1)), np.corrcoef(a, b)[0, 1]))
        if p in (10, 15, 25):
            both = limits([(x, y, c), (ours.lon, ours.lat, v)], places)
            rows.append(C.Row("%d s" % p, M.spline(x, y, c), (ours.lon, ours.lat, v), colours.VELOCITY, both,
                              "Phase velocity (km/s)", (-4, 4), relative=True))  # fmt: skip
    show("paths: period, pairs, difference median and spread (%)", paths)
    show("maps: period, difference median and spread (%), correlation", maps)
    return cfg, rows, places


def at_period(d, period):
    """The pairs of a dispersion table measured on both sides of a period, and their velocities at it."""
    f = np.unique(d["frequency_hz"])
    k = min(max(np.searchsorted(f, 1 / period * 0.999), 1), len(f) - 1)
    low, high = (np.sort(d[np.isclose(d["frequency_hz"], q)], order=["sta1", "sta2"]) for q in f[k - 1 : k + 1])
    name = lambda t: np.char.add(t["sta1"].astype(str), t["sta2"].astype(str))  # noqa: E731
    _, i, j = np.intersect1d(name(low), name(high), return_indices=True)
    w = (1 / period - f[k - 1]) / (f[k] - f[k - 1])
    return low[i], (1 - w) * low["c_kms"][i] + w * high["c_kms"][j]


def usant15_map(period):
    lines = gzip.open(PUBLISHED / ("R%02d_USANT15.pix.gz" % period), "rt").read().splitlines()
    mean = next(float(t.split(":")[1]) for t in lines if t.startswith("#PVELREF"))
    lat, lon, _, percent = np.array([t.split()[:4] for t in lines if t.strip() and t[0] != "#"], float).T
    lat = np.degrees(np.arctan(np.tan(np.radians(lat)) / (1 - 1 / 298.257223563) ** 2))  # they are geocentric
    lon = np.where(lon > 180, lon - 360, lon)
    x, y = np.unique(lon), np.unique(lat)
    c = np.full((x.size, y.size), np.nan)
    c[np.searchsorted(x, lon), np.searchsorted(y, lat)] = mean * (1 + percent / 100)
    near = (x > -121) & (x < -102), (y > 36) & (y < 51)
    return x[near[0]], y[near[1]], c[np.ix_(*near)]


def tibet():
    cfg, _ = C.run(RUNS / "tibet.yaml")
    places = C.stations(api.load_config(RUNS / "tibet_love.yaml"))
    lon, lat, depth, ours = api.read_model(cfg, joint=True)
    points = np.stack(np.meshgrid(lon, lat, 1000 * np.maximum(depth - DEPTH_SHIFT, 0), indexing="ij"), axis=-1)
    theirs = {}
    for name, file in (("vs_voigt_kms", "Model_Vs"), ("anisotropy_percent", "Model_RA")):  # lon, lat, -depth (m), value
        table = np.loadtxt(PUBLISHED / file)
        columns = np.round(table[:, 0], 2), np.round(table[:, 1], 2), np.round(-table[:, 2])
        axes = [np.unique(c) for c in columns]
        grid = np.empty([len(a) for a in axes])
        grid[tuple(np.searchsorted(a, c) for a, c in zip(axes, columns))] = table[:, 3]
        theirs[name] = RegularGridInterpolator(axes, grid, bounds_error=False)(points)
    use = between(places, lon, lat)[:, :, None] & (ours["dws_rayleigh"] > 0) & (ours["dws_love"] > 0)  # rays of both
    shown = [k for k, z in enumerate(depth[:-1]) if 6 <= z <= 50]
    means = [[m[name][:, :, k][use[:, :, k]].mean() for k in shown] for name in theirs for m in (theirs, ours)]
    show("tibet: depth, Vs published and SWANT, anisotropy published and SWANT", zip(depth[shown], *means))
    rows = []
    for z, name in ((20, "vs_voigt_kms"), (20, "anisotropy_percent"), (50, "anisotropy_percent")):
        k, vs = int(np.argmin(np.abs(depth - z))), name == "vs_voigt_kms"
        a, b = ((lon, lat, m[name][:, :, k]) for m in (theirs, ours))
        rows.append(C.Row("%g km" % depth[k], M.spline(*a), b, colours.VELOCITY if vs else colours.ANISOTROPY,
                          limits([a, b], places) if vs else (-10, 10), "Vs (km/s)" if vs else "Anisotropy (%)",
                          (-10, 10), relative=vs))  # fmt: skip
    return cfg, rows, places


def alaska():
    """Fast directions of the phase velocity at three periods, SWANT in black and Liu et al. (2022) in red."""
    cfg = api.load_config(RUNS / "alaska.yaml")
    folder = Path(cfg["output_dir"], "5_azimuthal", "data")
    table, places = read_table(folder / "period_maps.csv", ()), inv_figures.surfdata_stations(str(folder / "dsurftomo"))
    liu = np.loadtxt(PUBLISHED / "AK_Ray_azimap_8_85s_update.txt", skiprows=1)
    grid = lambda key: grid_model(np.c_[table["lon"], table["lat"], table["period_s"], table[key]])  # noqa: E731
    lon, lat, periods, c = grid("phase_kms")
    strength, fast, told = (grid(k)[3] for k in ("strength_percent", "fast_direction_deg", "interpretable"))
    x, y = nodes(lon, lat)
    use, numbers, layers = between(places, lon, lat), [], []
    for p in (8, 10, 12, 14, 16, 18, 20, 22, 24, 26):
        k = int(np.argmin(np.abs(np.log(periods / p))))
        if abs(periods[k] / p - 1) > 0.06:
            continue
        one = liu[liu[:, 2] == p]
        angle = 2 * np.radians(one[:, 5])
        at = LinearNDInterpolator(one[:, :2], np.c_[one[:, 3], one[:, 7] * np.cos(angle), one[:, 7] * np.sin(angle)])
        v, a, b = np.moveaxis(at(x, y), -1, 0)
        good = use & np.isfinite(a) & np.isfinite(c[:, :, k])
        clear = good & (told[:, :, k] > 0)
        half, theirs = 0.5 * np.hypot(a, b), 0.5 * np.degrees(np.arctan2(b, a))  # A2 is from peak to peak
        apart = np.abs((fast[:, :, k] - theirs + 90) % 180 - 90)
        numbers.append((p, periods[k], good.sum(), np.median(100 * (c[:, :, k] / v - 1)[good]),
                        np.corrcoef(c[:, :, k][good], v[good])[0, 1], clear.sum(), np.median(apart[clear]),
                        np.corrcoef(strength[:, :, k][clear], half[clear])[0, 1],
                        np.median(strength[:, :, k][clear]), np.median(half[clear])))  # fmt: skip
        if p in (10, 14, 20):
            layers.append(("%d s" % p, clear, (strength[:, :, k], fast[:, :, k]), (half, theirs)))
    show("alaska: period, ours, nodes, c median difference (%), correlation; nodes that can be interpreted, angle, "
         "correlation and medians of the strength", numbers)  # fmt: skip
    stride = max(1, int(np.ceil(max(len(lon), len(lat)) / 26)))
    take = np.zeros(use.shape, bool)
    take[::stride, ::stride] = True

    def overlay(i, cv, frame):
        _, clear, ours, theirs = layers[i]
        cv.fig.plot(data=M.hull_ring([s["lon"] for s in places.values()], [s["lat"] for s in places.values()]),
                    pen="0.5p,gray50", **frame.at)  # fmt: skip
        for name, (amount, angle), pen in (("theirs", theirs, "2.8p,%s" % colours.RED), ("ours", ours, "0.8p,black")):
            shown = take & clear
            half = 0.02 * (frame.region[1] - frame.region[0]) * amount[shown]
            turn = np.radians(angle[shown])
            dx, dy = half * np.sin(turn), half * np.cos(turn) * np.cos(np.radians(y[shown]))
            lines = [([a - p, a + p], [b - q, b + q]) for a, b, p, q in zip(x[shown], y[shown], dx, dy)]
            cv.fig.plot(data=segments(cv, name + str(i), lines), pen=pen, **frame.at)

    M.panels(cfg, [None] * len(layers), [n for n, *_ in layers], places, str(OUT / "alaska"), overlay=overlay,
             show_stations=False, relief=False)  # fmt: skip


FIGURES = {"dense": dense, "joint": joint, "usant15": usant15, "alaska": alaska, "tibet": tibet}
for name in sys.argv[4:] or FIGURES:
    made = FIGURES[name]()
    if made:
        cfg, rows, places = made
        first = "True" if name in ("dense", "joint") else "Published"
        C.compare(cfg, rows, places, str(OUT / name), (first, "SWANT", "Difference"))
    C.svg(str(OUT / name), "validation/%s.svg" % name)
