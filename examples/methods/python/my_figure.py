"""Vs at one depth and along one section, drawn with PyGMT from the results of any areal array: copy this file and change it.

python my_figure.py CONFIG OUT.pdf
"""

import sys

import numpy as np
import pygmt
import xarray as xr
from scipy.interpolate import RegularGridInterpolator

from swant import api

DEPTH = 0.4  # km, of the map
START, END = (104.951, 34.982), (105.049, 35.014)  # longitude, latitude of the ends of the section
SLOW_TO_FAST = "#e60000,#ffba03,#fffefd,#07fbff,#0000c8"

config, out = sys.argv[1:]
cfg = api.load_config(config)

# the model: values["vs_kms"][longitude, latitude, depth]
lon, lat, depth, values = api.read_model(cfg)
vs = RegularGridInterpolator((lon, lat, depth), values["vs_kms"])
pairs = api.read_correlations(cfg).pairs
stations = np.unique(np.r_[pairs[["lon1", "lat1"]].tolist(), pairs[["lon2", "lat2"]].tolist()], axis=0)

# the map, on a fine grid over the area of the stations
(west, south), (east, north) = stations.min(axis=0) - 0.005, stations.max(axis=0) + 0.005
x, y = np.linspace(west, east, 300), np.linspace(south, north, 300)
layer = xr.DataArray(vs((x[None, :], y[:, None], DEPTH)), coords={"lat": y, "lon": x}, dims=("lat", "lon"))

# the section, to the last inverted depth
t, z = np.linspace(0, 1, 400), np.linspace(0, depth[-2], 200)
length = 111.19 * np.hypot((END[0] - START[0]) * np.cos(np.radians(START[1])), END[1] - START[1])
at = START[0] + t * (END[0] - START[0]), START[1] + t * (END[1] - START[1])
section = xr.DataArray(
    vs((at[0][None, :], at[1][None, :], z[:, None])), coords={"z": z, "km": t * length}, dims=("z", "km")
)

fig = pygmt.Figure()
pygmt.config(FONT_ANNOT_PRIMARY="8p", FONT_LABEL="9p", MAP_FRAME_TYPE="plain", FORMAT_GEO_MAP="ddd.xxF")
low, high = np.percentile(layer, (2, 98))
pygmt.makecpt(cmap=SLOW_TO_FAST, series=[low, high], continuous=True, background=True)
fig.grdimage(layer, region=[west, east, south, north], projection="M7c", cmap=True, frame=["WSen", "a0.05"])
fig.plot(x=stations[:, 0], y=stations[:, 1], style="t0.25c", fill="black", pen="0.3p,white")
fig.plot(x=[START[0], END[0]], y=[START[1], END[1]], pen="1.5p,black")
fig.colorbar(frame=["xaf+lVs at %g km (km/s)" % DEPTH])

fig.shift_origin(xshift="9.5c")
low, high = np.percentile(section, (2, 98))
pygmt.makecpt(cmap=SLOW_TO_FAST, series=[low, high], continuous=True, background=True)
region = [0, length, 0, depth[-2]]
fig.grdimage(
    section, region=region, projection="X9c/-5c", cmap=True, frame=["WSen", "xaf+lDistance (km)", "yaf+lDepth (km)"]
)
fig.colorbar(frame=["xaf+lVs (km/s)"])
fig.savefig(out)
