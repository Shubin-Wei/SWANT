"""Figure of swant sources (5_sources/figures/sources), from the files in its data/, a map for every band: how well the
correlations fit a source at each point, relative to the best one (dB), blank below -6 dB; star: a source or scatterer above
the limit; line around it: its focal spot, where a single source there would fit half as well; arrow: only the direction of
the source is resolved.  The fits, their limits and the plane waves are in bands.csv and sources.csv."""

import h5py
import numpy as np
import xarray as xr

from .. import geo
from . import colours, maps, style
from . import gmt as G

FLOOR = -6.0  # dB
AROUND = 0.35  # of the extent of the stations, beyond them on each side


def make(cfg, step):
    bands, sources = (
        np.genfromtxt(step.path(name + ".csv"), delimiter=",", names=True, dtype=None, encoding=None, ndmin=1)
        for name in ("bands", "sources")
    )
    long = style.by_period(np.r_[bands["fmin_hz"], bands["fmax_hz"]])
    with h5py.File(step.path("maps.h5"), "r") as h, step.figure("sources"):
        stations = {k: dict(lon=x, lat=y) for k, (x, y) in enumerate(zip(h["lon"][:], h["lat"][:]))}
        middle = h["middle_lon_lat"][:]
        placed = sources[np.isfinite(sources["lon"])]
        some = [np.r_[h[q][:], placed[q]] for q in ("lon", "lat")]
        region = G.region(*some, pad=AROUND)
        grids = {row["band"]: Fields(h["band%d" % row["band"]], middle, region) for row in bands}

        def overlay(k, cv, m):
            band = bands["band"][k]
            for n, s in enumerate(sources[sources["band"] == band], 1):
                if s["place"] == "direction":
                    arrow(cv.fig, m, s["azimuth_deg"])
                    continue
                spot = grids[band].grid("spot%d" % n)
                cv.fig.grdcontour(spot, levels=[0.5], pen="1.1p,black", **m.at)
                cv.fig.plot(x=[s["lon"]], y=[s["lat"]], style="a0.42c", fill="red", pen="0.5p,black", **m.at)

        names = [band_name(row["fmin_hz"], row["fmax_hz"], long) for row in bands]
        maps.panels(
            cfg,
            [grids[b].decibels() for b in bands["band"]],
            names,
            stations,
            step.fig("sources"),
            colours.SPECTRUM,
            (FLOOR, 0.0),
            "Relative fit (dB)",
            one_bar=True,
            overlay=overlay,
            region=region,
            log=step.say,
        )


class Fields:
    """The maps of one band, on a grid of x and y (km) around middle (lon, lat), as grids of longitude and latitude."""

    def __init__(self, band, middle, region, n=maps.IMAGE_NODES):
        self.band = band
        self.lon, self.lat = np.linspace(*region[:2], n), np.linspace(*region[2:], n)
        self.x, self.y = geo.local_xy_km(*np.meshgrid(self.lon, self.lat), middle[1], middle[0])

    def grid(self, name):
        axis = self.band["axis_km"][:]
        v = maps.spline(axis, axis, self.band[name][:].T)(self.x, self.y)
        v[np.maximum(np.abs(self.x), np.abs(self.y)) > axis[-1]] = np.nan
        return xr.DataArray(v, coords=dict(lat=self.lat, lon=self.lon), dims=("lat", "lon"))

    def decibels(self):
        relative = self.grid("b") / float(self.band["b"][:].max())
        v = 10 * np.log10(relative.where(relative > 0))
        return v.where(v >= FLOOR)


def arrow(fig, m, azimuth):
    """From the middle of the map to its edge, towards the source."""
    W, E, S, N = m.region
    length = 0.42 * min(m.width, m.height)
    fig.plot(x=[(W + E) / 2], y=[(S + N) / 2], style="v0.4c+eA+a45", direction=[[90 - azimuth], [length]], fill="red",
             pen="1.6p,red", **m.at)  # fmt: skip


def band_name(lo, hi, long):
    if long:
        lo, hi = 1 / hi, 1 / lo
    return "%g to %g %s" % (float("%.2g" % lo), float("%.2g" % hi), "s" if long else "Hz")
