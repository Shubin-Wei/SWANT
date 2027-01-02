"""Figures of swant resolution (5_resolution/figures), from the files in its data/: averaging_kernels (kernels_figure) and

resolution_length, resolution_length_sections   the horizontal resolution
errors, errors_sections                         the standard deviation of Vs in percent (with --errors)

each as maps at the slice depths, all with the same colours, and along the sections of swant inv; a line array: the
sections alone.  The values are known at the nodes swant resolution evaluated, which reach the edge of the array.  Between
them they are interpolated for the drawing, smoothly (Clough & Tocher; along a line monotone cubic curves); from the
outermost nodes to the last stations the nearest value is drawn, and nothing where the nearest node has no value.
"""

import numpy as np
from scipy.interpolate import CloughTocher2DInterpolator, PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import KDTree

from .. import geo
from ..inversion.project import VS
from . import colours, kernels_figure, maps
from .inv_figures import drawn, inversion_stations, sheets, slice_depths
from .sections import Section, sections

NODES = 160  # across the surfaces interpolated between the evaluated nodes
BLUR = 0.02  # of their width: takes the edges of the triangles away


def make(cfg, step):
    stations = inversion_stations(cfg)
    with step.figure("averaging_kernels"):
        kernels_figure.draw(cfg, step.path(), stations, step.fig("averaging_kernels"), step.say)
    table = np.genfromtxt(step.path("resolution.csv"), delimiter=",", names=True)
    nodes = np.unique(np.c_[table["lon"], table["lat"]], axis=0)
    line = cfg["data"]["array"] == "line"
    if spread(nodes) < (1 if line else 2):
        step.say("  maps and sections not drawn: too few nodes for a picture (%d); raise --nodes" % len(nodes))
        return
    for column, name, table_of_colours, label in (
        ("horizontal_resolution_km", "resolution_length", colours.RESOLUTION, "Resolution length (km)"),
        ("sd_percent", "errors", colours.ERROR, "Standard deviation of %s (%%)" % VS[cfg["data"]["wave"]]),
    ):
        if column in table.dtype.names:
            known = table[np.isfinite(table[column]) & drawn(cfg, table["depth_km"])]
            low = 0.0 if name == "errors" else np.percentile(known[column], 2)
            look = table_of_colours, maps.rounded_range(low, np.percentile(known[column], 98)), label
            (along_line if line else areal)(cfg, step, name, known, column, nodes, look, stations)


def spread(nodes):
    """0: the nodes [n, 2] are one place, 1: along a line, 2: over an area."""
    return int(np.linalg.matrix_rank(nodes - nodes[0], tol=1e-5))


def areal(cfg, step, name, table, column, nodes, look, stations):
    at = {z: table[table["depth_km"] == z] for z in np.unique(table["depth_km"])}
    at = {z: t for z, t in at.items() if spread(np.c_[t["lon"], t["lat"]]) == 2}  # the depths with a surface
    depths = np.array(list(at))
    ring = maps.hull_ring(*(np.array([s[k] for s in stations.values()]) for k in ("lon", "lat")))
    layers = [surface(t, column, nodes, ring) for t in at.values()]
    lon, lat = layers[0][:2]
    model = lon, lat, depths, np.dstack([v for _, _, v in layers])
    for figure, some in sheets(name, slice_depths(cfg, depths)):
        with step.figure(figure):
            which = [int(np.argmin(np.abs(depths - z))) for z in some]
            shown = [clipped(*layers[k], ring) for k in which]
            names = ["%g km" % z for z in some]
            maps.panels(cfg, shown, names, stations, step.fig(figure), *look, one_bar=True, log=step.say)
    if cfg["plots"]["sections"]:
        with step.figure(name + "_sections"):
            lines = maps.lines_of(cfg, stations)
            rows = [Section(ln, model, *look, shown=[part_known(ln, *layer) for layer in layers]) for ln in lines]
            sections(cfg, rows, stations, step.fig(name + "_sections"), contours=False, log=step.say)


def surface(table, column, nodes, ring):
    """The values at scattered nodes as a smooth surface over the area of all nodes and of the ring -> (lon, lat, v [lon,
    lat]), NaN where the nearest of the nodes is not in the table."""
    lon, lat = (np.linspace(q.min(), q.max(), NODES) for q in np.r_[nodes, ring].T)
    here, z = np.c_[table["lon"], table["lat"]], table[column]
    at = tuple(np.meshgrid(lon, lat, indexing="ij"))
    v = np.clip(CloughTocher2DInterpolator(here, z, rescale=True)(at), z.min(), z.max())
    scale = np.cos(np.radians(lat.mean())), 1.0
    points = np.stack(at, axis=-1) * scale
    v = np.where(np.isfinite(v), v, z[KDTree(here * scale).query(points)[1]])
    given = (nodes[:, None] == here).all(axis=2).any(axis=1)
    known = given[KDTree(nodes * scale).query(points)[1]]
    blur = lambda q: gaussian_filter(q, BLUR * NODES, mode="nearest")
    return lon, lat, np.where(known, blur(np.where(known, v, 0)) / np.maximum(blur(known * 1.0), 1e-9), np.nan)


def clipped(lon, lat, v, ring):
    """The surface as a grid for the map: blank outside the ring and where it has no value."""
    grid = maps.image(lon, lat, v, ring)
    known = RegularGridInterpolator((lon, lat), np.isfinite(v) * 1.0)
    x, y = np.meshgrid(grid.lon, grid.lat)
    return grid.where(known((x, y)) > 0.5)


def part_known(line, lon, lat, v):
    """The distances (km) along the line between which the surface has values; NaN without any."""
    _, a, b = line
    t = np.linspace(0, 1, 2001)
    points = [np.clip(p + t * (q - p), axis[0], axis[-1]) for p, q, axis in zip(a, b, (lon, lat))]
    t = t[RegularGridInterpolator((lon, lat), np.isfinite(v) * 1.0)(np.c_[tuple(points)]) > 0.5]
    return (t[0] * maps.line_length(line), t[-1] * maps.line_length(line)) if len(t) > 1 else (np.nan, np.nan)


def along_line(cfg, step, name, table, column, nodes, look, stations):
    ((_, a, b),) = maps.section_lines(stations, line=True)
    scale = np.array(geo.km_per_degree(0.5 * (a[1] + b[1])))
    along = np.subtract(b, a) * scale
    length = maps.line_length(("", a, b))
    distance = lambda lon, lat: (np.c_[lon, lat] - a) * scale @ along / (along @ along) * length
    ends = np.clip([f(distance(*nodes.T)) for f in (np.min, np.max)], 0, length)
    fine = np.linspace(0, length, NODES)
    depths = np.unique(table["depth_km"])
    v, shown = np.empty((NODES, len(depths))), np.empty((len(depths), 2))
    for k, z in enumerate(depths):
        t = table[table["depth_km"] == z]
        s, same = np.unique(distance(t["lon"], t["lat"]).round(2), return_inverse=True)  # nodes side by side: the mean
        s0, s1 = np.clip(s[[0, -1]], *ends)
        shown[k] = 0 if s0 <= ends[0] + 0.01 else s0, length if s1 >= ends[1] - 0.01 else s1  # s: to 0.01 km
        mean = np.bincount(same.ravel(), t[column]) / np.bincount(same.ravel())
        v[:, k] = gaussian_filter1d(
            PchipInterpolator(s, mean)(np.clip(fine, s[0], s[-1])), BLUR * NODES, mode="nearest"
        )
    with step.figure(name + "_sections"):
        rows = [Section(("A", a, b), (fine, depths, v), *look, shown=shown)]
        sections(cfg, rows, stations, step.fig(name + "_sections"), where=False, contours=False, log=step.say)
