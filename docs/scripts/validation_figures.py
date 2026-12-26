"""The figures of the pages on validation: the reference, SWANT and their difference, and the numbers of the tables.

    python docs/scripts/validation_figures.py RUNS OUT [NAME ...]

RUNS holds the folders the examples were run into: quick, love, joint, areal, line, regional (examples/*/run.sh), and
tibet with the runs of southern Tibet in rayleigh and love and the published model in Model_Vs and Model_RA of
doi:10.5281/zenodo.18767697, and yellowstone with the run of the tutorial in tutorial/rayleigh.yaml and the model US.2016
(doi:10.17611/DP/EMCUS2016) in published.  OUT keeps the figures as PDF and PNG; docs/figures/validation gets them as SVG.
"""

import gzip
import sys
from pathlib import Path

import compare as C
import h5py
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import Delaunay

sys.path.insert(0, str(Path(__file__).parents[2] / "examples" / "scripts"))
import arrays  # noqa: E402
import model3d as D  # noqa: E402  the true model of the examples
import modes  # noqa: E402
import panels  # noqa: E402

from swant import api  # noqa: E402
from swant.plotting import colours, sections  # noqa: E402
from swant.plotting import maps as M  # noqa: E402

RUNS, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
DEPTH_SHIFT = 5.0  # km, added to the depths of the published model of southern Tibet, which count from sea level


def km(lon, lat):
    p = arrays.to_xy(np.ravel(lon), np.ravel(lat))
    return p[:, 0].reshape(np.shape(lon)), p[:, 1].reshape(np.shape(lat))


def numbers(text, rows):
    print(text)
    for row in rows:
        print("  " + "  ".join("%7.2f" % v for v in row))


def change(run, depths, limit=30, label="Change of Vs (%)"):
    """The change of the velocity at some depths against that of the true model, in percent of the ground beside the
    structures."""
    cfg, places = C.run(RUNS / run / "config.yaml")
    model = C.result(cfg, "4_inv", "vs_model.csv")
    x, y, depth, found, rows = panels.recovery(model)
    lon, lat = api.read_model(model)[:2]
    numbers("%s: depth, correlation, share of the amplitude" % run, rows)
    out = []
    for z in depths:
        k = int(np.argmin(np.abs(depth - z)))
        out.append(C.Row("%g km" % depth[k], lambda p, q, z=depth[k]: 100 * D.anomaly(*km(p, q), z),
                         (lon, lat, found[:, :, k]), colours.CHANGE, (-limit, limit), label))  # fmt: skip
    return cfg, out, places


def velocity_maps():
    cfg, places = C.run(RUNS / "quick" / "config.yaml")
    ours = api.read_maps(cfg, "phase")
    true = np.load(Path(modes.HERE, "maps_3d.npz"))
    f, x = true["freqs"], true["x"]
    inside = np.max(np.abs(np.meshgrid(*panels.grid_km(ours.lon, ours.lat), indexing="ij")), axis=0) <= 5.7
    rows = []
    for p in (0.67, 1.0, 2.0):
        k = int(np.argmin(np.abs(ours.period - p)))
        c = RegularGridInterpolator((np.log(f),), true["c"][0])([np.log(1 / ours.period[k])])[0]
        at = RegularGridInterpolator((x, x), c, bounds_error=False, fill_value=None)
        one = np.median(at(tuple(np.meshgrid(*panels.grid_km(ours.lon, ours.lat), indexing="ij")))[inside])
        rows.append(C.Row("%.2g s" % ours.period[k], lambda a, b, at=at, one=one: 100 * (at(km(a, b)) / one - 1),
                          (ours.lon, ours.lat, 100 * (ours.values["v_kms"][:, :, k] / one - 1)), colours.CHANGE,
                          (-25, 25), "Change of c (%)"))  # fmt: skip
    return cfg, rows, places


def anisotropy():
    cfg, places = C.run(RUNS / "joint" / "rayleigh.yaml")
    lon, lat, depth, values = api.read_model(cfg, joint=True)
    rows = []
    for z in (0.2, 0.5, 0.75):
        k = int(np.argmin(np.abs(depth - z)))
        rows.append(C.Row("%g km" % depth[k], lambda p, q, z=depth[k]: 100 * (D.gamma(*km(p, q), z - 1e-3) - 1),
                          (lon, lat, 100 * (values["vsh_vsv"][:, :, k] - 1)), colours.ANISOTROPY, (-10, 10),
                          "Vsh/Vsv - 1 (%)", (-10, 10)))  # fmt: skip
    return cfg, rows, places


def line():
    """Three sections, one below the other."""
    cfg, places = C.run(RUNS / "line" / "part2" / "config.yaml")
    lon, lat, depth, values = api.read_model(C.result(cfg, "4_inv", "vs_model.csv"))
    at = np.meshgrid(*panels.grid_km(lon, lat), depth, indexing="ij")
    beside = np.abs(D.anomaly(*at)) < 0.01
    v, data = values["vs_kms"], values["dws"] > 0
    found = 100 * (v / np.nanmedian(np.where(beside & data, v, np.nan), axis=(0, 1)) - 1)
    ends = M.section_lines(places, line=True)[0]
    # the true model on a grid of its own, fine along the line and in depth
    x, y, z = np.linspace(lon[0], lon[-1], 300), np.linspace(lat[0], lat[-1], 300), np.linspace(0, 2, 81)
    X, Y = np.meshgrid(x, y, indexing="ij")
    true = np.stack([100 * D.anomaly(*km(X, Y), d) for d in z], axis=-1)
    same = np.stack([RegularGridInterpolator((lon, lat, depth), found)((X, Y, np.full_like(X, d))) for d in z], axis=-1)
    rows = [
        sections.Section(ends, (x, y, z, v), colours.CHANGE, (-30, 30), "Change of Vs (%)", name)
        for v, name in ((true, "True"), (same, "SWANT"), (same - true, "Difference"))
    ]
    return sections.sections(cfg, rows, places, str(OUT / "line"), zmax=1.95, where=False, contours=False)


def usant15():
    cfg, places = C.run(RUNS / "regional" / "config.yaml")
    ours = api.read_maps(cfg, "phase")
    rows = []
    for p in (10, 15, 20):
        lines = gzip.open(RUNS / "regional/usant15" / ("R%02d_USANT15.pix.gz" % p), "rt").read().splitlines()
        mean = next(float(t.split(":")[1]) for t in lines if t.startswith("#PVELREF"))
        lat, lon, _, percent = np.array([t.split()[:4] for t in lines if t.strip() and t[0] != "#"], float).T
        lat = np.degrees(np.arctan(np.tan(np.radians(lat)) / (1 - 1 / 298.257223563) ** 2))  # they are geocentric
        lon = np.where(lon > 180, lon - 360, lon)
        x, y = np.unique(lon), np.unique(lat)
        c = np.full((x.size, y.size), np.nan)
        c[np.searchsorted(x, lon), np.searchsorted(y, lat)] = mean * (1 + percent / 100)
        near = (x > -114) & (x < -106), (y > 38) & (y < 43)
        k = min(max(np.searchsorted(ours.period, p * 0.999), 1), len(ours.period) - 1)  # ours, between its periods
        w = np.log(p / ours.period[k - 1]) / np.log(ours.period[k] / ours.period[k - 1])
        v = (1 - w) * ours.values["v_kms"][:, :, k - 1] + w * ours.values["v_kms"][:, :, k]
        rows.append(published_row("%d s" % p, (x[near[0]], y[near[1]], c[np.ix_(*near)]), (ours.lon, ours.lat, v), places,
                                  colours.velocity(cfg), "Phase velocity (km/s)", difference=(-4, 4), relative=True))  # fmt: skip
    return cfg, rows, places


def yellowstone():
    cfg, places = C.run(RUNS / "yellowstone/tutorial/rayleigh.yaml")
    lon, lat, depth, values = api.read_model(C.result(cfg, "4_inv", "vs_model.csv"))
    with h5py.File(RUNS / "yellowstone/published/US.2016.nc") as h:
        x, y, z = h["longitude"][:].astype(float) - 360, h["latitude"][:].astype(float), h["depth"][:]
        near = np.flatnonzero((x > -119) & (x < -105)), np.flatnonzero((y > 39) & (y < 49))
        theirs = (
            h["vsv"][:, near[1][0] : near[1][-1] + 1, near[0][0] : near[0][-1] + 1].transpose(2, 1, 0).astype(float)
        )
    theirs[theirs > 100] = np.nan
    x, y = x[near[0]], y[near[1]]
    hull = Delaunay([(s["lon"], s["lat"]) for s in places.values()])
    use = hull.find_simplex(np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1)) >= 0
    rows, table = [], []
    for k, d in enumerate(depth[:-1]):
        if d < 5:
            continue
        one, v = theirs[:, :, np.argmin(np.abs(z - d))], values["vs_kms"][:, :, k]
        a = RegularGridInterpolator((x, y), one)(np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1)[use])
        apart = 100 * (v[use] / a - 1)
        table.append((d, a.mean(), v[use].mean(), np.median(apart), 1.4826 * np.median(np.abs(apart - np.median(apart))),
                      np.corrcoef(a, v[use])[0, 1]))  # fmt: skip
        if d in (10, 20, 50):
            rows.append(published_row("%g km" % d, (x, y, one), (lon, lat, v), places, colours.velocity(cfg), "Vs (km/s)",
                                      difference=(-10, 10), relative=True))  # fmt: skip
    numbers("yellowstone: depth, Vs published and SWANT, difference median and spread (%), correlation", table)
    return cfg, rows, places


def published_row(name, theirs, ours, places, table, label, limits=None, **options):
    """A Row for a published grid; limits: those of both fields between the stations."""
    ring = M.hull_ring([s["lon"] for s in places.values()], [s["lat"] for s in places.values()])
    if limits is None:
        both = np.concatenate([np.ravel(M.image(*g, ring)) for g in (theirs, ours)])
        lo, hi = np.nanpercentile(both, (1, 99))
        limits = (np.floor(lo * 20) / 20, np.ceil(hi * 20) / 20)
    surface = M.spline(*theirs)
    return C.Row(name, surface, ours, table, limits, label, **options)


def tibet():
    cfg, _ = C.run(RUNS / "tibet/rayleigh.yaml")
    places = C.stations(api.load_config(RUNS / "tibet/love.yaml"))
    lon, lat, depth, ours = api.read_model(RUNS / "tibet/rayleigh/5_joint/data/anisotropic_model.csv")
    points = np.stack(np.meshgrid(lon, lat, 1000 * np.maximum(depth - DEPTH_SHIFT, 0), indexing="ij"), axis=-1)
    theirs = {}
    for name, file in (("vs_voigt_kms", "Model_Vs"), ("anisotropy_percent", "Model_RA")):  # lon, lat, -depth (m), value
        table = np.loadtxt(RUNS / "tibet" / file)
        columns = np.round(table[:, 0], 2), np.round(table[:, 1], 2), np.round(-table[:, 2])
        axes = [np.unique(c) for c in columns]
        grid = np.empty([len(a) for a in axes])
        grid[tuple(np.searchsorted(a, c) for a, c in zip(axes, columns))] = table[:, 3]
        theirs[name] = RegularGridInterpolator(axes, grid)(points)
    hull = Delaunay([(s["lon"], s["lat"]) for s in places.values()])
    use = hull.find_simplex(np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1)) >= 0
    use = use[:, :, None] & (ours["dws_rayleigh"] > 0) & (ours["dws_love"] > 0)  # rays of both waves
    shown = [k for k, z in enumerate(depth[:-1]) if z >= 6]
    means = [[m[name][:, :, k][use[:, :, k]].mean() for k in shown] for name in theirs for m in (theirs, ours)]
    numbers("tibet: depth, Vs published and SWANT, anisotropy published and SWANT", zip(depth[shown], *means))
    rows = []
    for z, name in ((20, "vs_voigt_kms"), (20, "anisotropy_percent"), (50, "anisotropy_percent")):
        k = int(np.argmin(np.abs(depth - z)))
        vs = name == "vs_voigt_kms"
        rows.append(published_row(
            "%g km" % depth[k], (lon, lat, theirs[name][:, :, k]), (lon, lat, ours[name][:, :, k]), places,
            colours.velocity(cfg) if vs else colours.ANISOTROPY, "Vs (km/s)" if vs else "Anisotropy (%)",
            None if vs else (-10, 10), difference=(-10, 10), relative=vs))  # fmt: skip
    return cfg, rows, places


FIGURES = {
    "vs": lambda: change("quick", (0, 0.4, 1.0)),
    "vsh": lambda: change("love", (0, 0.2, 0.6), label="Change of Vsh (%)"),
    "areal": lambda: change("areal/part2", (0, 0.5, 1.0)),
    "velocity_maps": velocity_maps,
    "anisotropy": anisotropy,
    "line": line,
    "usant15": usant15,
    "yellowstone": yellowstone,
    "tibet": tibet,
}
for name in sys.argv[3:] or FIGURES:
    made = FIGURES[name]()
    if not isinstance(made, str):
        cfg, rows, places = made
        C.compare(cfg, rows, places, str(OUT / name), *(
            [("Published", "SWANT", "Difference")] if name in ("usant15", "yellowstone", "tibet") else []))  # fmt: skip
    C.svg(str(OUT / name), "validation/%s.svg" % name)
