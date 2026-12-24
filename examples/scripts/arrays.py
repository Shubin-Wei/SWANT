"""Station layouts of the synthetic examples, in km east and north of the array centre (LON0, LAT0).

quick  36 stations: 6 x 6 nodes 2.0 km apart, each moved at random by up to 0.5 km (~11 x 11 km); the quick example and
       the small examples that start from it (love, joint, resolution)
areal  100 stations: 10 x 10 nodes 1.5 km apart, each moved at random by up to 0.45 km (~14 x 14 km)
line   81 stations 0.20 km apart on a straight line of azimuth 350 degrees through (-1.8, 0) km, each moved at random by
       up to 20 m across it; from south to north it crosses the fault zone, the sedimentary basin and the buried pluton
       of the 3-D model (model3d.py)
"""

import numpy as np

from swant.geo import km_per_degree

LON0, LAT0 = 105.0, 35.0
KX, KY = km_per_degree(LAT0)  # on the WGS84 ellipsoid, as the distances of SWANT
LINE_CENTRE = np.array([-1.8, 0.0])
LINE_AZIMUTH = np.radians(350.0)
LINE_ALONG = np.array([np.sin(LINE_AZIMUTH), np.cos(LINE_AZIMUTH)])


def stations(kind):
    """-> (xy [n, 2] km, names)."""
    if kind in ("quick", "areal"):
        side, spacing, shift, letter = (6, 2.0, 0.5, "Q") if kind == "quick" else (10, 1.5, 0.45, "S")
        rng = np.random.default_rng(1)
        g = (np.arange(side) - (side - 1) / 2) * spacing
        X, Y = np.meshgrid(g, g)
        xy = np.c_[X.ravel(), Y.ravel()] + rng.uniform(-shift, shift, (side**2, 2))
        return xy, ["%s%03d" % (letter, k + 1) for k in range(len(xy))]
    rng = np.random.default_rng(5)
    s = (np.arange(81) - 40) * 0.20
    across = rng.uniform(-0.02, 0.02, s.size)
    return on_line(s, across), ["L%03d" % (k + 1) for k in range(s.size)]


def on_line(s, across=0.0):
    """The points s km along the line from its centre (north positive), across km to its right -> xy [n, 2]."""
    s, across = np.broadcast_arrays(np.asarray(s, float), across)
    return LINE_CENTRE + s[:, None] * LINE_ALONG + across[:, None] * np.array([LINE_ALONG[1], -LINE_ALONG[0]])


def to_lonlat(xy):
    return LON0 + xy[:, 0] / KX, LAT0 + xy[:, 1] / KY


def to_xy(lon, lat):
    return np.c_[(lon - LON0) * KX, (lat - LAT0) * KY]
