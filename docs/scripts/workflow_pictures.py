"""The six small pictures of the workflow figure, without axes, from the results of a run.

    python docs/scripts/workflow_pictures.py CONFIG OUT

CONFIG: of a finished run of an areal array, with swant checker.
"""

import sys
from pathlib import Path

import compare as C
import h5py
import numpy as np
import xarray as xr
from scipy.signal import butter, sosfiltfilt

from swant import api
from swant.plotting import colours, maps
from swant.plotting import gmt as G

SIZE = 4.9, 3.45  # cm, as in workflow.py
cfg, places = C.run(sys.argv[1])
OUT = Path(sys.argv[2])
cfg["plots"]["relief"] = "auto"
panel = "X%gc/%gc" % SIZE


class Map(maps.Frame):
    """The map of the stations, its region widened to the shape of the pictures."""

    def __init__(self):
        super().__init__(places, width=SIZE[0])
        W, E, S, N = self.region
        more = SIZE[1] / SIZE[0] / (self.height / self.width)
        if more > 1:
            S, N = (S + N) / 2 - more * (N - S) / 2, (S + N) / 2 + more * (N - S) / 2
        else:
            W, E = (W + E) / 2 - (E - W) / more / 2, (W + E) / 2 + (E - W) / more / 2
        self.region = W, E, S, N
        self.at = dict(region=[W, E, S, N], projection="M%gc" % SIZE[0])

    def marks(self, fig):
        fig.plot(x=self.lon, y=self.lat, style="t0.14c", fill="black", pen="0.25p,white", **self.at)
        fig.basemap(frame="0", **self.at)


def picture(name, make, region=None):
    G.draw(cfg, make, str(OUT / name), region=region)


def download(cv, relief):
    lo, hi = np.nanpercentile(relief["topo"], (0.5, 99.9))
    m.ground(cv.fig, relief, cv.cpt("terrain", colours.TERRAIN, float(lo), float(hi)))
    m.marks(cv.fig)


def slice_of(values, lon, lat, table, limits):
    ring = maps.hull_ring(m.lon, m.lat)

    def make(cv, relief):
        m.ground(cv.fig, relief)
        cpt = cv.cpt("v", table, *limits)
        cv.fig.grdimage(
            maps.image(lon, lat, values, ring), cmap=cpt, nan_transparent=True, transparency=maps.OVER_RELIEF, **m.at
        )
        m.marks(cv.fig)

    return make


def clean(cv, relief):
    """Half an hour of the records of nine stations."""
    days = sorted(Path(cfg["output_dir"], "1_clean/data/days").glob("*.h5"))
    day = days[len(days) // 2]
    with h5py.File(day) as h:
        fs = float(h.attrs["fs"])
        rows = np.linspace(0, len(h["data"]) - 1, 9).astype(int)
        n, noon = int(1800 * fs), h["data"].shape[1] // 2
        records = np.nan_to_num(np.stack([h["data"][r][noon : noon + n] for r in rows]))
    here = dict(region=[0, n, -0.8, len(rows) - 0.2], projection=panel)
    for k, r in enumerate(records):
        cv.fig.plot(x=np.arange(n), y=k + 0.42 * r / np.abs(r).max(), pen="0.35p,black", **here)
    cv.fig.basemap(frame="0", **here)


def correlate(cv, relief):
    """The correlations, filtered, averaged in bins of distance."""
    lag, ccf, pairs, fs, _ = api.read_correlations(cfg)
    band = np.array([0.05, 0.1]) if fs <= 2 else np.array([0.5, 2.0])
    wave = sosfiltfilt(butter(3, band, "band", fs=fs, output="sos"), ccf, axis=1)
    slow = float(cfg["data"]["velocity_range_kms"][0])
    low, top = np.percentile(pairs["dist_km"], (1, 97))
    edges = np.linspace(low, top, 41)
    bins = np.digitize(pairs["dist_km"], edges) - 1
    keep = np.abs(lag) <= top / slow
    image = np.zeros((40, keep.sum()))
    for k in range(40):
        if np.any(bins == k):
            w = wave[bins == k][:, keep]
            w = np.mean(w / np.abs(w).max(axis=1, keepdims=True), axis=0)
            image[k] = w / np.abs(w).max()
    grid = xr.DataArray(image, coords=dict(d=0.5 * (edges[1:] + edges[:-1]), t=lag[keep]), dims=("d", "t"))
    here = dict(region=[lag[keep][0], lag[keep][-1], grid.d.values[0], grid.d.values[-1]], projection=panel)
    cv.fig.grdimage(grid, cmap=cv.cpt("c", colours.CORRELATION, -0.8, 0.8), interpolation="c", dpi=200, **here)
    cv.fig.basemap(frame="0", **here)


def dispersion(cv, relief):
    """The phase velocities of all pairs, their median and the reference, against log period."""
    t = api.read_dispersion(cfg)
    t = t[np.isfinite(t["c_kms"])]
    reference = api.read_reference(cfg)
    f, count = np.unique(t["frequency_hz"], return_counts=True)
    f = f[count >= 20]
    x = lambda f: -np.log10(f)
    lo, hi = np.percentile(t["c_kms"], (0.5, 99.5))
    here = dict(region=[x(f[-1]), x(f[0]), lo - 0.1 * (hi - lo), hi + 0.1 * (hi - lo)], projection=panel)
    names, which = np.unique(np.char.add(t["sta1"].astype(str), t["sta2"].astype(str)), return_inverse=True)
    for k in np.random.default_rng(1).permutation(len(names))[:400]:
        c = np.sort(t[which == k], order="frequency_hz")
        cv.fig.plot(x=x(c["frequency_hz"]), y=c["c_kms"], pen="0.25p,gray70", **here)
    cv.fig.plot(x=x(reference["frequency_hz"]), y=reference["c_ref_kms"], pen="1.4p," + colours.RED, **here)
    median = [np.median(t["c_kms"][t["frequency_hz"] == v]) for v in f]
    cv.fig.plot(x=x(f), y=median, pen="1.6p,black", **here)
    cv.fig.basemap(frame="0", **here)


m = Map()
picture("download", download, m.region)
picture("clean", clean)
picture("correlate", correlate)
picture("dispersion", dispersion)
lon, lat, depth, values = api.read_model(C.result(cfg, "4_inv", "vs_model.csv"))
k = int(np.argmin(np.abs(depth - 0.12 * depth[-1])))
v = values["vs_kms"][:, :, k]
limits = np.nanpercentile(maps.image(lon, lat, v, maps.hull_ring(m.lon, m.lat)), (2, 98))
picture("inversion", slice_of(v, lon, lat, colours.velocity(cfg), limits), m.region)
folder = sorted(p.name for p in Path(cfg["output_dir"]).glob("5_checker_*"))[0]
t = np.genfromtxt(C.result(cfg, folder, "model.csv"), delimiter=",", names=True)
t = t[t["depth_km"] == depth[k]]
lon, lat = np.unique(t["lon"]), np.unique(t["lat"])
v = np.empty((len(lon), len(lat)))
v[np.searchsorted(lon, t["lon"]), np.searchsorted(lat, t["lat"])] = t["dvs_percent"]
picture("checks", slice_of(v, lon, lat, colours.CHANGE, (-10, 10)), m.region)
