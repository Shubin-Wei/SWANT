"""Maps drawn with GMT: the station map and map panels, all with the same frame, scale bar, station symbols and relief;
and the geometry of the station array (its hull, the lines of its sections).

Values at the nodes of a grid are drawn as a smooth surface (cubic splines through the nodes; the node values are not
changed), blank outside the convex hull of the stations.
"""

import numpy as np
from scipy.interpolate import NearestNDInterpolator, RectBivariateSpline

from .. import geo
from . import colours
from . import gmt as G

IMAGE_NODES = 400  # nodes across an image, for display
OVER_RELIEF = 20  # transparency (%) of the colours over the relief


class Frame:
    """The map of the stations: its region, its size (cm), the intervals of its coordinates."""

    def __init__(self, stations, width=None, box=None, region=None):
        """width: cm; box: the largest (width, height) instead; region: (W, E, S, N), None: around the stations."""
        self.lon = np.array([s["lon"] for s in stations.values()])
        self.lat = np.array([s["lat"] for s in stations.values()])
        self.region = W, E, S, N = region or G.region(self.lon, self.lat)
        ratio = G.mercator_height(1.0, W, E, S, N)
        self.width = width or min(box[0], box[1] / ratio)
        self.height = self.width * ratio
        # a number needs about 1.6 cm along the bottom and 1.2 cm along the side
        self.dx = _coordinates(W, E, max(1.5, min(5, self.width / 1.7)))
        self.dy = _coordinates(S, N, max(1.5, min(5, self.height / 1.3)))
        self.at = dict(region=list(self.region), projection="M%.3fc" % self.width)

    def symbol(self):
        """Size (cm) of the station triangles, smaller when there are many."""
        n = len(self.lon)
        return (0.24 if n < 60 else 0.19 if n < 150 else 0.13) * min(1.0, 0.55 + self.width / 14)

    def scale(self, *, name=None):
        """The length (km), corner and whether to place the scale bar outside the frame: lower left, or lower right when
        stations are in the way, or above the top corner when stations occupy both bottom corners."""
        W, E, S, N = self.region
        x, y = (self.lon - W) / (E - W) * self.width, (self.lat - S) / (N - S) * self.height
        km_per_cm = geo.km_per_degree(0.5 * (S + N))[0] * (E - W) / self.width
        r = 0.5 * self.symbol()
        for part in (1 / 3, 1 / 5):  # of the width
            km = G.scale_km(W, E, S, N, part)
            box_w = 0.55 + km / km_per_cm + 0.95 + r
            box_h = 0.4 + 0.55 + r
            for corner in ("BL", "BR"):
                near = x if corner == "BL" else self.width - x
                if not np.any((near > 0) & (near < box_w) & (y > 0) & (y < box_h)):
                    return km, corner, False
        name_cm = 0.19 * len(name) if name else 0.0
        for part in (1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 8, 1 / 10):
            km = G.scale_km(W, E, S, N, part)
            if km / km_per_cm + 0.95 + name_cm < self.width - 0.25:
                break
        return km, ("TR" if name else "TL"), True

    def gap(self):
        """The distance (cm) to a map on the right at which the coordinates below their corners do not meet."""
        W, E = self.region[:2]
        cm, half = self.width / (E - W), 0.65  # half: of a number
        spill = (half - cm * (E - self.dx * np.floor(E / self.dx)), half - cm * (self.dx * np.ceil(W / self.dx) - W))
        return 0.1 + sum(max(0.0, over) for over in spill)

    def ground(self, fig, relief, coloured=None):
        """The relief below the map: in light grey, or in the colour table coloured of the elevations."""
        if relief and coloured:
            fig.grdimage(relief["topo"], shading=relief["shade"], cmap=coloured, **self.at)
        elif relief:
            fig.grdimage(relief["shade"], cmap=relief["grey"], **self.at)

    def stations(self, fig, colour="black"):
        fig.plot(x=self.lon, y=self.lat, style="t%.3fc" % self.symbol(), fill=colour, pen="0.3p,white", **self.at)

    def finish(self, fig, stations=True, scale=True, left=True, bottom=True, name=None):
        """What lies on top: the stations, the frame with its coordinates, the scale bar, the name of the map above
        its upper left corner."""
        import pygmt
        from pygmt.params import Position

        if stations:
            self.stations(fig)
        with pygmt.config(**G.MAP_FRAME, **G.geo_format(self.dx, self.dy)):
            sides = ("W" if left else "w") + ("S" if bottom else "s") + "ne"
            steps = ["xa%gf%g" % (self.dx, self.dx), "ya%gf%g" % (self.dy, self.dy)]
            fig.basemap(frame=[sides, *steps], **self.at)
        if scale:
            km, corner, outside = self.scale(name=name)
            if outside:
                anchor = "BR" if corner == "TR" else "BL"
                xoff = "0.55c" if corner == "TR" else "0c"
                place = Position(corner, cstype="outside", anchor=anchor, offset=(xoff, "0.32c"))
                style = G.MAP_FRAME | dict(
                    MAP_SCALE_HEIGHT="2.6p",
                    FONT_ANNOT_PRIMARY="7p,%s" % G.BOLD,
                    FONT_LABEL="7.5p,%s" % G.FONT,
                    MAP_LABEL_OFFSET="2p",
                    MAP_ANNOT_OFFSET_PRIMARY="1.5p",
                )
            else:
                place = Position(corner, cstype="inside", offset=("0.55c", "0.4c"))
                style = G.MAP_FRAME
            with pygmt.config(**style):
                fig.scalebar(length="%gk" % km, position=place, fancy=True, label="km", label_alignment="right")
        if name:
            fig.text(
                position="TL",
                text=name,
                font="9p,%s" % G.BOLD,
                justify="BL",
                offset="0c/0.12c",
                no_clip=True,
                **self.at,
            )


def _coordinates(lo, hi, n):
    """The interval of about n coordinates from lo to hi, two of them at least."""
    while True:
        step = G.nice_step(hi - lo, n, (1, 2, 5, 10))
        if np.floor(hi / step) - np.ceil(lo / step) >= 1:
            return step
        n *= 1.5


def terrain(cv, relief):
    """The colour table of the elevations."""
    lo, hi = np.nanpercentile(relief["topo"], (0.5, 99.9))
    return cv.cpt("terrain", colours.TERRAIN, float(lo), float(hi))


def station_map(cfg, stations, out, log=print, *, unused=None):
    """The stations with cleaned data as black triangles, unused ones of the station table as open circles, on coloured
    relief; each {name: dict(lon, lat)}."""
    unused = unused or {}
    m = Frame(stations | unused, box=(12.0, 13.0))
    used = Frame(stations, width=m.width) if stations else None

    def make(cv, relief):
        fig = cv.fig
        if relief:
            table = terrain(cv, relief)
            m.ground(fig, relief, table)
        if unused:
            fig.plot(
                x=[s["lon"] for s in unused.values()],
                y=[s["lat"] for s in unused.values()],
                style="c%.3fc" % m.symbol(),
                fill="white",
                pen="0.7p,black",
                label="Not used (%d)+S0.24c" % len(unused),
                **m.at,
            )
        if stations:
            fig.plot(
                x=used.lon,
                y=used.lat,
                style="t%.3fc" % m.symbol(),
                fill="black",
                pen="0.3p,white",
                label="Used (%d)+S0.24c" % len(stations),
                **m.at,
            )
        m.finish(fig, stations=False)
        if unused:
            fig.legend(position="JTR+jBR+o0c/0.15c", box=False)
        if relief:
            length = min(8.0, 0.7 * m.width)
            place = "x%.3fc/-0.9c+w%.2fc/0.28c+h+jTC" % (m.width / 2, length)
            cv.colorbar(length, 8, 9, cmap=table, position=place, frame=["xaf+lElevation (m)"])

    return G.draw(cfg, make, out, log, region=m.region)


def hull_ring(lon, lat):
    """Closed convex hull [n + 1, 2] of the points (an areal spread; a line has no hull)."""
    from scipy.spatial import ConvexHull, QhullError

    from ..config import ConfigError

    xy = np.c_[lon, lat]
    try:
        h = ConvexHull(xy)
    except QhullError:
        raise ConfigError("the stations lie on a straight line: set data.array: line") from None
    return xy[np.r_[h.vertices, h.vertices[:1]]]


def inside_polygon(x, y, ring):
    """Points (x, y) inside the closed ring [n + 1, 2] (crossing-number rule)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    inside = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(ring[:-1], ring[1:]):
        if y0 == y1:
            continue
        crosses = (y0 > y) != (y1 > y)
        inside ^= crosses & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return inside


def velocity_range(*fields):
    """Colour range of absolute velocities, for all the fields drawn with it: 98 % of the values, ends rounded outwards.
    The median, which is the ground most of a map consists of, stays in the middle third of the colours, where they are
    light: the side of the few values is made half as wide as the other at least."""
    v = np.concatenate([np.ravel(f)[np.isfinite(np.ravel(f))] for f in fields])
    lo, middle, hi = np.percentile(v, (1, 50, 99))
    if hi <= lo:  # one velocity everywhere
        return float(0.99 * lo), float(1.01 * lo)
    lo, hi = min(lo, middle - (hi - middle) / 2), max(hi, middle + (middle - lo) / 2)
    return rounded_range(lo, hi)


def rounded_range(lo, hi):
    """lo and hi rounded outwards to a tenth of their difference (1, 2, 5 x 10^k)."""
    if hi <= lo:  # one value everywhere
        lo, hi = 0.99 * lo, 1.01 * lo if lo else 1.0
    step = geo.nice_number((hi - lo) / 10, "nearest", (1.0, 2.0, 5.0))
    return float("%.6g" % (step * np.floor(lo / step + 1e-9))), float("%.6g" % (step * np.ceil(hi / step - 1e-9)))


def spline(x, y, v):
    """The surface through the nodes v [x, y]: a function (x, y) of values within the extremes of the nodes.  Nodes
    without a value take that of the nearest one: mask them after."""
    v = np.asarray(v, float)
    known = np.isfinite(v)
    if not known.all():
        X, Y = np.meshgrid(x, y, indexing="ij")
        v = np.where(known, v, NearestNDInterpolator(np.c_[X[known], Y[known]], v[known])(X, Y))
    surface = RectBivariateSpline(x, y, v, kx=min(3, len(x) - 1), ky=min(3, len(y) - 1))
    return lambda p, q: np.clip(surface(p, q, grid=False), v.min(), v.max())


def image(lon, lat, v, ring, n=IMAGE_NODES):
    """The nodes v [lon, lat] as a grid (xarray) for grdimage: a smooth surface, blank outside the closed ring."""
    import xarray as xr

    x, y = np.linspace(lon[0], lon[-1], n), np.linspace(lat[0], lat[-1], n)
    X, Y = np.meshgrid(x, y)
    fine = np.where(inside_polygon(X, Y, ring), spline(lon, lat, v)(X, Y), np.nan)
    return xr.DataArray(fine, coords=dict(lat=y, lon=x), dims=("lat", "lon"))


def panels(cfg, layers, names, stations, out, table=None, limits=None, label=None, *, ncol=None, one_bar=False,
           overlay=None, show_stations=True, ring=None, region=None, relief=None, log=print):  # fmt: skip
    """Maps side by side, each with its name inside and a colour bar below it.

    layers         one per map: (lon, lat, v [lon, lat]), or a grid ready to be drawn (xarray), or None: no colours
    table, limits, label
                   colours (a list of colours.py or a .cpt file), range (lo, hi) and title of the colour bar: one for all
                   maps, or a list with one for each
    one_bar        one colour bar below all maps (they have the same colours and range)
    overlay        overlay(k, canvas, frame) draws on map k, below the stations; its lines take **frame.at
    ring           the closed outline [n, 2] beyond which the layers are blank; None: the hull of the stations
    region         (W, E, S, N) of the maps; None: around the stations
    relief         whether the relief is drawn; None: below colours
    """
    n = len(names)
    if ncol is None:  # wide maps: two in a row
        ncol = 2 if Frame(stations, width=1.0, region=region).height < 0.6 else 3
    ncol = min(ncol, n)
    nrow = (n + ncol - 1) // ncol
    each = lambda v, many: list(v) if many else [v] * n
    tables = each(table, isinstance(table, (list, tuple)) and (table[0] is None or not str(table[0]).startswith("#")))
    ranges = each(limits, limits is not None and np.ndim(limits[0]) == 1)
    labels = each(label, isinstance(label, (list, tuple)))
    m = Frame(stations, box=({1: 9.0, 2: 7.0}.get(ncol, 5.4), 8.0), region=region)
    coloured = any(lay is not None for lay in layers)
    if ring is None and any(isinstance(lay, tuple) for lay in layers):
        ring = hull_ring(m.lon, m.lat)
    own = coloured and not one_bar
    gx, gy = max(0.7 if own else 0.35, m.gap()), 2.85 if own else 0.85
    x0, y0 = 1.8, 2.8

    def make(cv, ground):
        fig = cv.fig
        for k in range(n):
            col, row = k % ncol, k // ncol
            cv.at(x0 + col * (m.width + gx), y0 + (nrow - 1 - row) * (m.height + gy))
            m.ground(fig, ground)
            cpt = None
            if layers[k] is not None:
                cpt = cv.cpt("panel%d" % k, tables[k], *ranges[k])
                fig.grdimage(
                    image(*layers[k], ring) if isinstance(layers[k], tuple) else layers[k],
                    cmap=cpt,
                    nan_transparent=True,
                    transparency=OVER_RELIEF if ground else None,
                    **m.at,
                )
            if overlay is not None:
                overlay(k, cv, m)
            last = k + ncol >= n  # nothing below it
            m.finish(fig, show_stations, scale=k == 0, left=col == 0, bottom=own or last, name=names[k])
            if own and cpt:
                _bar(cv, cpt, ranges[k], labels[k], m.width / 2, min(5.0, 0.85 * m.width))
        if coloured and one_bar:
            cv.at(x0, y0)
            total = ncol * (m.width + gx) - gx
            _bar(cv, cv.cpt("bar", tables[0], *ranges[0]), ranges[0], labels[0], total / 2, min(8.0, 0.7 * total))

    return G.draw(cfg, make, out, log, region=m.region if (coloured if relief is None else relief) else None)


def _bar(cv, cpt, limits, label, x, length):
    """A colour bar below the present map, its middle at x (cm); from 0 up: nothing below the bar."""
    ends = "f" if limits[0] == 0 else ""
    place = "x%.3fc/-0.85c+w%.2fc/0.28c+h+jTC+e%s" % (x, length, ends)
    cv.colorbar(length, 8, 9, cmap=cpt, position=place, frame=["x%s+l%s" % (G.ticks(*limits), label)])


def section_marks(fig, m, lines):
    """The section lines [(name, (lon0, lat0), (lon1, lat1))] on the map m, dashed red; below the stations."""
    for _, a, b in lines:
        for pen in ("2.4p,white", "1.1p,%s,6_3" % colours.RED):
            fig.plot(x=[a[0], b[0]], y=[a[1], b[1]], pen=pen, **m.at)


def section_names(fig, m, lines):
    """The names of the ends of the section lines, A and A'; above the stations."""
    for name, a, b in lines:
        kx = np.cos(np.radians(a[1]))
        u = np.array([(b[0] - a[0]) * kx, b[1] - a[1]])
        u = 0.22 * u / np.hypot(*u)  # cm: the letters beyond the ends of the line
        for font in ("10p,%s,%s=2p,white" % (G.BOLD, colours.RED), "10p,%s,%s" % (G.BOLD, colours.RED)):
            for p, text, side in ((a, name, -1), (b, name + "'", 1)):
                fig.text(x=p[0], y=p[1], text=text, font=font, justify="CM", no_clip=True,
                         offset="%.2fc/%.2fc" % tuple(side * u), **m.at)  # fmt: skip


def clip_section_line(line, lon, lat):
    """Clip a section line (name, (lon0, lat0), (lon1, lat1)) to the model grid bounds [lon[0], lon[-1]] x
    [lat[0], lat[-1]]."""
    name, (lon0, lat0), (lon1, lat1) = line
    dlon, dlat = lon1 - lon0, lat1 - lat0
    t0, t1 = 0.0, 1.0
    for delta, start, lo, hi in (
        (dlon, lon0, float(lon[0]), float(lon[-1])),
        (dlat, lat0, float(lat[0]), float(lat[-1])),
    ):
        if delta == 0:
            if start < lo or start > hi:
                raise ValueError("section line %s does not intersect the model grid" % name)
            continue
        ta, tb = sorted(((lo - start) / delta, (hi - start) / delta))
        t0, t1 = max(t0, ta), min(t1, tb)
    if t1 <= t0:
        raise ValueError("section line %s does not intersect the model grid" % name)
    return (name, (lon0 + t0 * dlon, lat0 + t0 * dlat), (lon0 + t1 * dlon, lat0 + t1 * dlat))


def inside_ring(line, ring):
    """The distances (km) along a section line of its first and its last point inside the closed ring [n, 2]; NaN
    where it does not cross it."""
    _, a, b = line
    t = np.linspace(0, 1, 2001)
    inside = t[inside_polygon(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), ring)]
    if len(inside) < 2:
        return np.nan, np.nan
    return inside[0] * line_length(line), inside[-1] * line_length(line)


def lines_of(cfg, stations):
    """The section lines of the array: plots.section_lines, or those of section_lines cut where the stations end."""
    line = cfg["data"]["array"] == "line"
    given = cfg["plots"]["section_lines"]
    if given and not line:
        return [(chr(ord("A") + k), tuple(q[:2]), tuple(q[2:])) for k, q in enumerate(given)]
    lines = section_lines(stations, line)
    return lines if line else [inside_hull(ln, stations) for ln in lines]


def inside_hull(line, stations):
    """The part of the section line between the stations: inside their convex hull."""
    name, a, b = line
    ring = hull_ring(*(np.array([s[k] for s in stations.values()]) for k in ("lon", "lat")))
    ends = np.array(inside_ring(line, ring)) / line_length(line)
    return (name, *(tuple(float(p + t * (q - p)) for p, q in zip(a, b)) for t in ends))


def section_lines(stations, line=False):
    """Two sections through the centre of the stations along the principal directions of their distribution, from
    the first to the last station projected on each (line=False); or one section along the principal direction
    (line=True, for data.array: line) -> [(name, (lon, lat) start, (lon, lat) end)]."""
    lon = np.array([s["lon"] for s in stations.values()])
    lat = np.array([s["lat"] for s in stations.values()])
    lon0, lat0 = float(lon.mean()), float(lat.mean())
    kx, ky = geo.km_per_degree(lat0)
    x, y = (lon - lon0) * kx, (lat - lat0) * ky
    w, v = np.linalg.eigh(np.cov(np.c_[x, y].T))
    out = []
    for name, u in (("A", v[:, 1]), ("B", v[:, 0]))[: 1 if line else 2]:
        if u[0] < 0:  # west to east (a north-south line south to north)
            u = -u
        if abs(u[0]) < 1e-6 and u[1] < 0:
            u = -u
        p = x * u[0] + y * u[1]
        s0, s1 = float(p.min()), float(p.max())
        out.append(
            (name, (lon0 + s0 * u[0] / kx, lat0 + s0 * u[1] / ky), (lon0 + s1 * u[0] / kx, lat0 + s1 * u[1] / ky))
        )
    return out


def line_length(line):
    """Length (km) of a section line (name, (lon0, lat0), (lon1, lat1))."""
    _, a, b = line
    return float(geo.geodesic_km(*a, *b)[0])
