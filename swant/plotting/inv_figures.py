"""Figures of swant inv (4_inv/figures); start_model and residuals: inv_curves.

paths        the paths of a short, a middle and a long period (an areal array)
slices       Vs at up to SLICES depths, each with its own colour range; more depths (plots.slice_depths_km): slices_2 ...
sections     Vs along plots.section_lines, or the two principal directions of the station distribution through its
             centre, beside a map of them, with the ground and the stations near them above; a line array: along the line
sections_change  the same relative to the mean of each depth under the stations, in percent
coverage     the derivative weight sum (DWS, the sum of the derivatives of all travel times with respect to a node: path
             density and depth kernels together) along the same sections
(data.wave: love: the velocity is labelled Vsh)
"""

import os

import numpy as np

from .. import geo
from ..inversion.project import VS, grid_model
from ..inversion.run import PROJECT, read_table
from ..step import data_dir
from ..steps import STEPS
from . import colours, inv_curves, maps, style
from .inv_curves import _clean_period
from .sections import Section, sections

SLICES = 6  # maps in one figure at most
PATHS = 2000  # paths drawn on a map at most: more only make the grey denser and the file larger


def slice_depths(cfg, dep):
    """The depth nodes to draw: those nearest plots.slice_depths_km, else SLICES of dep, the inverted ones (the fixed
    half-space below them is not drawn)."""
    want = cfg["plots"]["slice_depths_km"]
    if want:
        return [float(dep[np.argmin(np.abs(dep - z))]) for z in want]
    return spread(dep, SLICES)


def drawn(cfg, depth, folder=STEPS["inv"].folder):
    """Which of the depths the figures show: down to half the longest wavelength of the inversion, the usual estimate of
    the investigation depth (Foti et al. 2018); the model goes on to where the waves sense nothing
    (start_model.depth_nodes).  At least two nodes, and as deep as plots.slice_depths_km."""
    curve = read_table(os.path.join(data_dir(cfg, folder), "start_fit.csv"), ("velocity",))
    phase = curve["velocity"] == "phase"
    curve = curve[phase] if phase.any() else curve
    half = float((curve["period_s"] * curve["v_average_kms"]).max()) / 2
    nodes = np.unique(depth)
    return depth <= max(half, *nodes[:2], *(cfg["plots"]["slice_depths_km"] or ())) + 1e-6


def spread(values, most):
    """At most so many of the values, evenly spread from the first to the last."""
    at = np.unique(np.linspace(0, len(values) - 1, min(most, len(values))).round().astype(int))
    return [float(values[i]) for i in at]


def sheets(name, items, most=SLICES):
    """The items in figures of at most so many: (name, the first), (name_2, the next) ..."""
    for i in range(0, len(items), most):
        yield name + ("_%d" % (i // most + 1) if i else ""), items[i : i + most]


def surfdata_stations(pdir):
    """Unique stations present in surfdata.dat -> {index: dict(lon, lat)}."""
    _, rows = read_paths(pdir)
    pts = set(zip(np.round(rows[:, 1], 6), np.round(rows[:, 2], 6))) | set(
        zip(np.round(rows[:, 3], 6), np.round(rows[:, 4], 6))
    )
    return {k: dict(lon=float(lo), lat=float(la)) for k, (lo, la) in enumerate(sorted(pts))}


def inversion_stations(cfg):
    """The stations of the inversion of swant inv."""
    return surfdata_stations(data_dir(cfg, STEPS["inv"].folder, PROJECT))


def make(cfg, step):
    pdir = step.path(PROJECT)
    dpi = int(cfg["plots"]["dpi"])
    name = VS[cfg["data"]["wave"]]
    with step.figure("vs_model_1d"):
        inv_curves.start_model(step, dpi, name, lambda z: drawn(cfg, z))
    with step.figure("residuals"):
        inv_curves.residuals(pdir, step.fig("residuals"), dpi)
    a = np.loadtxt(step.path("vs_model.csv"), delimiter=",", skiprows=1)
    a = a[a[:, 2] < a[:, 2].max()]  # the fixed half-space (the last depth) is not drawn
    a = a[drawn(cfg, a[:, 2])]
    step.say(
        "  figures down to %g km, about half the longest wavelength; the deeper nodes, which the data hardly constrain,"
        " are in vs_model.csv" % a[:, 2].max()
    )
    sta = surfdata_stations(pdir)
    is_line = cfg["data"]["array"] == "line"
    model = grid_model(a[:, :4])
    if is_line:
        step.say("  line array (data.array = line): the section along the line, no depth slices")
    else:
        with step.figure("paths"):
            paths(cfg, pdir, sta, step.fig("paths"), step.say)
        slices(cfg, step, model, sta)
    if not is_line and not cfg["plots"]["sections"]:
        step.say("  sections skipped (plots.sections = false)")
        return
    with step.figure("sections"):
        limits = cfg["plots"]["vs_range_kms"] or velocity_range(model, sta, is_line)
        rows = [Section(ln, model, colours.VELOCITY, limits, "%s (km/s)" % name) for ln in tracks(cfg, sta, model)]
        sections(cfg, rows, sta, step.fig("sections"), log=step.say)
    with step.figure("sections_change"):
        changes(cfg, model, sta, name, step.fig("sections_change"), step.say)
    with step.figure("coverage"):
        coverage(cfg, grid_model(a[:, [0, 1, 2, 5]]), sta, step.fig("coverage"), step.say)


def changes(cfg, model, sta, name, out, log=print):
    """The sections of the model relative to its mean under the stations at each depth: the lateral differences, which the
    increase with depth hides in the velocities.  Nodes without a value are left out of the mean."""
    lon, lat, dep, v = model
    is_line = cfg["data"]["array"] == "line"
    under = _inside(sta, lon, lat, len(dep), is_line) & np.isfinite(v)
    change = 100 * (v / np.array([v[:, :, k][under[:, :, k]].mean() for k in range(len(dep))]) - 1)
    most = maps.rounded_range(0.0, max(0.1, float(np.percentile(np.abs(change[under]), 98))))[1]
    label = "@~D@~%s (%%)" % name
    rows = [
        Section(ln, (lon, lat, dep, change), colours.CHANGE, (-most, most), label) for ln in tracks(cfg, sta, model)
    ]
    sections(cfg, rows, sta, out, where=not is_line, contours=False, log=log)


def tracks(cfg, sta, model):
    """The section lines of the array inside the grid of the model (lon, lat, ...)."""
    return [maps.clip_section_line(ln, *model[:2]) for ln in maps.lines_of(cfg, sta)]


def velocity_range(model, sta, is_line):
    """maps.velocity_range of the model under the stations."""
    lon, lat, dep, v = model
    return maps.velocity_range(v[_inside(sta, lon, lat, len(dep), is_line)])


def slices(cfg, step, model, sta, name="slices"):
    """Vs at the slice depths, each with its own colour range, as depth slices are usually drawn when Vs changes much
    more with depth than laterally (e.g. Fang et al. 2015)."""
    lon, lat, dep, v = model
    inside = _inside(sta, lon, lat, 1, False)[:, :, 0]
    for figure, depths in sheets(name, slice_depths(cfg, dep)):
        layers = [v[:, :, int(np.argmin(np.abs(dep - z)))] for z in depths]
        with step.figure(figure):
            maps.panels(
                cfg,
                [(lon, lat, layer) for layer in layers],
                ["%g km" % z for z in depths],
                sta,
                step.fig(figure),
                [colours.VELOCITY] * len(layers),
                [maps.velocity_range(layer[inside]) for layer in layers],
                "%s (km/s)" % VS[cfg["data"]["wave"]],
                log=step.say,
            )


def coverage(cfg, model, sta, out, log=print):
    lon, lat, dep, dws = model
    is_line = cfg["data"]["array"] == "line"
    seen = dws[_inside(sta, lon, lat, len(dep), is_line)]
    lo, hi = np.log10(np.percentile(seen[seen > 0], (2, 100)))
    model = lon, lat, dep, np.log10(np.maximum(dws, 10**lo))
    limits = np.floor(2 * lo) / 2, np.ceil(2 * hi) / 2
    label = "log@-10@- of the derivative weight sum"
    rows = [Section(ln, model, colours.COVERAGE, limits, label) for ln in tracks(cfg, sta, model)]
    sections(cfg, rows, sta, out, where=not is_line, contours=False, log=log)


def _inside(sta, lon, lat, nz, line):
    """Nodes inside the convex hull of the stations [nlon, nlat, nz] (for the colour range); for a line array, or
    a spread too narrow to hold a node, the nodes within one node spacing of a station."""
    slon = np.array([s["lon"] for s in sta.values()])
    slat = np.array([s["lat"] for s in sta.values()])
    LO, LA = np.meshgrid(lon, lat, indexing="ij")
    m = np.zeros(LO.shape, bool) if line else maps.inside_polygon(LO, LA, maps.hull_ring(slon, slat))
    if not m.any():
        kx, ky = geo.km_per_degree(float(np.mean(slat)))
        d = np.hypot((LO[..., None] - slon) * kx, (LA[..., None] - slat) * ky).min(axis=-1)
        m = d <= min(np.min(np.diff(lon)) * kx, np.min(np.diff(lat)) * ky)  # one node spacing
    return np.repeat(m[:, :, None], nz, axis=2)


def _pick_periods(ks, periods):
    """The first, a middle and the last of the indices ks (1-based) of periods (or frequencies), clean round values
    (1, 2, 5 x 10^k; then 1, 1.5, 2, 2.5, 4, 5, 7.5 x 10^k) preferred over 0.333 etc."""
    for steps in ((1.0, 2.0, 5.0), (1.0, 1.5, 2.0, 2.5, 4.0, 5.0, 7.5)):
        pool = [k for k in ks if _clean_period(periods[k - 1], steps)]
        if len(pool) >= min(3, len(ks)):
            break
    else:
        pool = list(ks)
    return sorted({int(pool[int(round(q * (len(pool) - 1)))]) for q in (0.0, 0.5, 1.0)})


def read_paths(pdir):
    """surfdata.dat -> (DSurfTomo.in control, rows: period index, lon, lat of the source, lon, lat of the receiver)."""
    from ..inversion import dsurf_input

    c = dsurf_input.read_control(os.path.join(pdir, "DSurfTomo.in"))
    nrc = len(c.periods_rc)
    rows, per = [], None
    with open(os.path.join(pdir, "surfdata.dat")) as fh:
        for ln in fh:
            f = ln.split()
            if ln.startswith("#"):  # period block knum: phase blocks first, then group blocks
                src, per = (float(f[1]), float(f[2])), int(f[3]) + (nrc if int(f[5]) == 1 else 0)
            elif f:
                rows.append((per, src[1], src[0], float(f[1]), float(f[0])))
    return c, np.array(rows)


def paths(cfg, pdir, sta, out, log=print):
    """The paths of a short, a middle and a long period: those of the phase velocities, or of the group velocities where
    only these were inverted."""
    c, a = read_paths(pdir)
    periods = np.asarray(c.periods_all)
    ks = np.unique(a[:, 0]).astype(int)
    ks = ks[ks <= len(c.periods_rc)] if (ks <= len(c.periods_rc)).any() else ks
    long = style.by_period(1 / periods[ks - 1])
    values = periods if long else 1 / periods
    pick = _pick_periods(ks, values)

    def overlay(i, cv, m):
        rows = a[a[:, 0] == pick[i]]
        if len(rows) > PATHS:
            log("  paths at %s: %d of %d drawn" % (names[i], PATHS, len(rows)))
            rows = rows[np.linspace(0, len(rows) - 1, PATHS).astype(int)]
        path = os.path.join(cv.tmp, "paths%d.txt" % i)
        with open(path, "w") as fh:  # one segment per path
            for r in rows:
                fh.write(">\n%.6f %.6f\n%.6f %.6f\n" % tuple(r[1:]))
        pen, clear = ("0.25p,gray15", 50) if len(rows) < 1000 else ("0.1p,gray15", 70)
        cv.fig.plot(data=path, pen=pen, transparency=clear, **m.at)
        m.stations(cv.fig, colours.RED)

    names = ["%g %s" % (float("%.3g" % values[k - 1]), "s" if long else "Hz") for k in pick]
    maps.panels(
        cfg, [None] * len(pick), names, sta, out, ncol=3, overlay=overlay, show_stations=False, relief=True, log=log
    )
