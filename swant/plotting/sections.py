"""Vertical sections of a model, drawn with GMT: a map of where they lie, and for each line the ground above it with the
stations near it, then one section or several (the model, its error, a checkerboard and what came back of it ...) that
fill their frames.
"""

import os
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

from .. import geo
from . import colours, maps
from . import gmt as G

SAMPLES = (600, 240)  # along and down a section, for display
WIDTH, BESIDE = 13.0, 10.5  # cm, of every section; beside the map of their lines
GROUND = 0.95  # cm, height of the ground above a section


@dataclass
class Section:
    """One picture along a line: the model (lon, lat, depth, v [lon, lat, depth]), or (distance along the line (km), depth,
    v [distance, depth]), in the colours table over limits, the title of its colour bar, and its name, written inside the
    lower left corner."""

    line: tuple  # (name, (lon, lat) of the start, of the end), as maps.section_lines
    model: tuple
    table: object
    limits: tuple
    label: str
    name: str = ""
    shown: object = (-np.inf, np.inf)  # distances (km) between which it is drawn, or a row of them for each depth
    box: tuple | None = None  # outlined: distances (km) of its ends, depths of its top and bottom


def along(model, a, b, zmax):
    """The model under the straight line a-b, a smooth surface through the nodes of each depth and monotone between the
    depths -> (distances (km), depths, v [depth, distance])."""
    dep, v = model[-2:]
    t = np.linspace(0, 1, SAMPLES[0])
    s = t * maps.line_length(("", a, b))
    if len(model) == 3:
        layers = PchipInterpolator(model[0], v)(np.clip(s, model[0][0], model[0][-1])).T
    else:
        x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        layers = np.array([maps.spline(*model[:2], v[:, :, k])(x, y) for k in range(len(dep))])
    z = np.linspace(dep[0], zmax, SAMPLES[1])
    return s, z, PchipInterpolator(dep, layers)(z)


def directions(a, b):
    """The compass directions of the two ends of the line a-b: ("W", "E"), ("SW", "NE") ..."""
    names = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    east, north = (b[0] - a[0]) * np.cos(np.radians(a[1])), b[1] - a[1]
    k = int(np.round(np.degrees(np.arctan2(east, north)) / 45)) % 8
    return names[(k + 4) % 8], names[k]


def near(stations, a, b, whole=False):
    """Distances along the line a-b of the stations within half a station spacing of it (whole: of all stations)."""
    lon = np.array([s["lon"] for s in stations.values()])
    lat = np.array([s["lat"] for s in stations.values()])
    kx, ky = geo.km_per_degree(0.5 * (a[1] + b[1]))
    ux, uy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
    L = np.hypot(ux, uy)
    full = maps.line_length(("", a, b))  # on the ellipsoid, as the axis has it
    x, y = (lon - a[0]) * kx, (lat - a[1]) * ky
    s, off = (x * ux + y * uy) / L, np.abs(y * ux - x * uy) / L
    spacing = float(np.median(geo.nearest_neighbour_km(lon, lat)))
    return s[(s > -1e-6) & (s < L + 1e-6) & (whole | (off <= 0.5 * spacing))] * full / L


def height(length, zmax, width):
    """Height (cm) of a section: true to scale where that is neither flat nor taller than wide."""
    return float(np.clip(zmax * width / length, 0.24 * width, 0.5 * width))


def sections(cfg, rows, stations, out, zmax=None, *, where=True, contours=None, axis=None, log=print):
    """The Sections rows from top to bottom, all of one width, beside a map of their lines (where; above that of a line
    array); those of one line, one after the other, share the ground above.  One colour bar below when all have the same colours, else one beside each.  contours: whether
    lines of equal value are drawn; None: plots.contours.  axis: the title of the vertical axis and the numbers
    on it {position: text}; None: the depth."""
    contours = cfg["plots"]["contours"] if contours is None else contours
    zmax = float(max(r.model[-2][-1] for r in rows)) if zmax is None else float(zmax)
    if zmax <= 0:
        log("  %s.png not drawn: the model has one depth above its half-space" % os.path.basename(out))
        return None
    lines = list({r.line[0]: r.line for r in rows}.values())
    is_line = cfg["data"]["array"] == "line"
    lengths = {ln[0]: maps.line_length(ln) for ln in lines}
    beside = where and not is_line
    w = BESIDE if beside else WIDTH
    tall = height(max(lengths.values()), zmax, w)
    first = [i == 0 or rows[i - 1].line[0] != r.line[0] for i, r in enumerate(rows)]
    last = [i == len(rows) - 1 or first[i + 1] for i in range(len(rows))]
    one_bar = len({(str(r.table), tuple(r.limits), r.label) for r in rows}) == 1
    m = maps.Frame(stations, box=(7.2, 7.2) if beside else (9.0, 7.0))
    x0 = 2.0 + (m.width + 2.2 if beside else 0)

    def make(cv, relief):
        y = 60.0  # cm: downwards from here
        heights = {ln[0]: elevation(relief["topo"], *ln[1:]) if relief else None for ln in lines}
        unit = "km" if relief and max(np.nanmax(el) - np.nanmin(el) for el in heights.values()) >= 1000 else "m"
        if where:
            y -= m.height
            cv.at(2.0 if beside else x0 + (w - m.width) / 2, y)
            m.ground(cv.fig, relief)
            if not is_line:
                maps.section_marks(cv.fig, m, lines)
            m.finish(cv.fig)
            if not is_line:
                maps.section_names(cv.fig, m, lines)
            y = 60.7 if beside else y - 1.5
        for i, r in enumerate(rows):
            name, a, b = r.line
            L = lengths[name]
            if first[i]:
                y -= 0.7 + (GROUND if relief else 0.15)
                cv.at(x0, y)
                ground(cv, heights[name], unit, L, w, near(stations, a, b, is_line))
                named = directions(a, b) if is_line else (name, name + "'")
                ends(cv.fig, w, *named, above=(GROUND if relief else 0.3) + 0.12)
            y -= tall + (0 if first[i] else 0.25)
            cv.at(x0, y)
            cpt = cv.cpt("section%d" % i, r.table, *r.limits)
            picture(cv, r, cpt, L, w, tall, zmax, contours, last[i], axis)
            if not one_bar:
                h = 0.9 * tall
                place = "x%.3fc/%.3fc+w%.2fc/0.28c+jML%s" % (w + 0.35, tall / 2, h, _ends_of_bar(r.limits))
                step = G.ticks(*r.limits, 3)
                cv.colorbar(h, 8, 9, cmap=cpt, position=place, frame=["x%s+l%s" % (step, r.label)])
            if last[i]:
                y -= 1.3
        if one_bar:
            r = rows[0]
            cv.at(x0, y)
            place = "x%.3fc/0c+w7c/0.28c+h+jTC%s" % (w / 2, _ends_of_bar(r.limits))
            cpt = cv.cpt("bar", r.table, *r.limits)
            cv.colorbar(7.0, 8, 9, cmap=cpt, position=place, frame=["x%s+l%s" % (G.ticks(*r.limits), r.label)])

    return G.draw(cfg, make, out, log, region=m.region)


def _ends_of_bar(limits):
    return "+ef" if limits[0] == 0 else "+e"


def elevation(topo, a, b):
    """The elevation (m) of the grid topo at SAMPLES[0] points of the line a-b."""
    t = np.linspace(0, 1, SAMPLES[0])
    lat, lon = (topo.coords[d].values for d in topo.dims)
    points = np.c_[a[1] + t * (b[1] - a[1]), a[0] + t * (b[0] - a[0])]
    return RegularGridInterpolator((lat, lon), topo.values, bounds_error=False)(points)


def ground(cv, el, unit, L, w, at):
    """The elevation el (m) along the line, in the unit, with the stations at distances at on it; None: the stations
    alone."""
    import pygmt

    fig = cv.fig
    if el is None:
        if len(at):  # GMT takes no empty table
            fig.plot(x=at, y=np.zeros(len(at)), style="i0.2c", fill="black", no_clip=True, offset="0c/0.1c",
                     region=[0, L, 0, 1], projection="X%.3fc/0.15c" % w)  # fmt: skip
        return
    s = np.linspace(0, L, SAMPLES[0])
    if unit == "km":
        el = el / 1000
    lo, hi = float(np.nanmin(el)), float(np.nanmax(el))
    span = max(hi - lo, 0.02 if unit == "km" else 10.0)
    here = dict(region=[0, L, lo - 0.45 * span, hi + 0.45 * span], projection="X%.3fc/%.3fc" % (w, GROUND))
    base = here["region"][2]
    fig.plot(x=np.r_[0, s, L], y=np.r_[base, el, base], fill="gray60", pen="0.5p,black", **here)
    step = G.nice_step(span, 2)
    numbers = ["%g" % v for v in np.arange(np.ceil(lo / step), hi / step + 0.4) * step]
    marks = os.path.join(cv.tmp, "elevations.txt")  # clear of the numbers of the section below
    with open(marks, "w") as fh:
        fh.writelines("%s a\n" % v for v in numbers)
    # the title is longer than the axis: beside short numbers it is moved out, clear of those of the section below
    short = max(0, 4 - max(map(len, numbers), default=0))
    with pygmt.config(MAP_LABEL_OFFSET="%gp" % (4 + 4.5 * short)):  # a digit of 8 points is 4.5 points wide
        fig.basemap(frame=["Wsen", "yc%s+lElev. (%s)" % (marks, unit)], **here)
    if len(at):
        fig.plot(x=at, y=np.interp(at, s, el), style="i0.18c", fill="black", offset="0c/0.08c", no_clip=True, **here)


def ends(fig, w, start, end, above=GROUND + 0.12):
    """The names of the ends so many cm above the origin of a panel w wide."""
    for x, text, side in ((0, start, "BL"), (1, end, "BR")):
        fig.text(x=x, y=0, text=text, font="11p,%s,%s" % (G.BOLD, colours.RED), justify=side, no_clip=True,
                 offset="0c/%.2fc" % above, region=[0, 1, 0, 1], projection="X%.3fc/1c" % w)  # fmt: skip


def picture(cv, r, cpt, L, w, tall, zmax, contours, bottom, axis=None):
    """The section r in a frame of w x tall cm; bottom: with the numbers of the distance."""
    import xarray as xr

    fig = cv.fig
    s, z, v = along(r.model, r.line[1], r.line[2], zmax)
    s = np.linspace(0, L, len(s))
    shown = np.atleast_2d(r.shown)
    if len(shown) > 1:
        shown = shown[np.argmin(np.abs(z[:, None] - r.model[-2]), axis=1)]
    v = np.where((s >= shown[:, :1]) & (s <= shown[:, 1:]), v, np.nan)
    grid = xr.DataArray(v, coords=dict(z=z, s=s), dims=("z", "s"))
    here = dict(region=[0, L, 0, zmax], projection="X%.3fc/-%.3fc" % (w, tall))
    fig.grdimage(grid, cmap=cpt, nan_transparent=True, **here)
    if contours:
        step = geo.nice_number((r.limits[1] - r.limits[0]) / 8, "nearest")
        fig.grdcontour(grid, levels=step, annotation="%g+f7p,%s" % (2 * step, G.FONT), pen="0.35p,gray20",
                       label_placement="d4c", **here)  # fmt: skip
    x = "xa%gf%g" % ((G.nice_step(L, 6),) * 2)
    depth = "ya%gf%g+lDepth (km)" % ((G.nice_step(zmax, 4),) * 2)
    if axis:
        numbers = os.path.join(cv.tmp, "axis.txt")
        with open(numbers, "w") as fh:
            fh.writelines("%g a %s\n" % pair for pair in axis[1].items())
        depth = "yc%s+l%s" % (numbers, axis[0])
    fig.basemap(frame=["WSen" if bottom else "Wsen", x + ("+lDistance (km)" if bottom else ""), depth], **here)
    if r.box is not None:
        x0, x1, top, bottom_km = r.box
        for pen in ("2.6p,white", "1.2p,black"):
            fig.plot(x=[x0, x1, x1, x0, x0], y=[top, top, bottom_km, bottom_km, top], pen=pen, **here)
    if r.name:
        fig.text(position="BL", text=r.name, font="9p,%s" % G.BOLD, offset="0.15c/0.15c", fill="white@15",
                 clearance="0.08c", **here)  # fmt: skip
