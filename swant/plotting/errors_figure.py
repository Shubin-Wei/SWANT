"""Figure of swant resolution --errors (5_resolution/figures/errors.png): Vs and its standard deviation in percent
(sd_percent of resolution.csv; inversion/model_errors says what is in it) at the same places, the errors on one scale from 0:

areal array  maps at up to MAPS depths, Vs above and its error below
line array   the section along the line, Vs above and its error below (as Nouibat et al. 2021, fig. 6, and Bird et al.
             2026, fig. 4)

The errors are known at the nodes swant resolution evaluated, the dots.  Between them they are interpolated for the
drawing; beyond the outermost ones nothing is drawn.
"""

import os

import numpy as np
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator

from .. import geo
from ..inversion.project import grid_model
from ..step import data_dir
from ..steps import STEPS
from . import maps, style
from .inv_figures import VS, _inside, slice_depths

MAPS = 4  # depths: one row


def make(cfg, step, stations):
    """Draws nothing when the results have no errors."""
    table = np.genfromtxt(step.path("resolution.csv"), delimiter=",", names=True)
    if "sd_percent" not in table.dtype.names:
        return
    line = cfg["data"]["array"] == "line"
    nodes, at = np.unique(np.c_[table["lon"], table["lat"]], axis=0, return_inverse=True)
    depths, layer = np.unique(table["depth_km"], return_inverse=True)
    sd = np.empty((len(nodes), len(depths)))
    sd[at.ravel(), layer] = table["sd_percent"]
    if np.linalg.matrix_rank(nodes - nodes[0], tol=1e-5) < (1 if line else 2):
        step.say("  figures/errors.png not drawn: too few nodes for a picture (%d); raise --nodes" % len(nodes))
        return
    model = np.loadtxt(os.path.join(data_dir(cfg, STEPS["inv"].folder), "vs_model.csv"), delimiter=",", skiprows=1)
    lon, lat, dep, vs = grid_model(model[:, :4])
    model = lon, lat, dep[:-1], vs[:, :, :-1]  # without the fixed half-space
    with step.figure("errors", maps=not line):
        (section if line else depth_maps)(cfg, step, model, stations, nodes, sd)


def error_range(sd):
    """The same for all depths, so that they can be compared."""
    return 0.0, geo.nice_number(np.percentile(sd, 98), "up", style.HALVES)


def depth_maps(cfg, step, model, stations, nodes, sd):
    lon, lat, dep, vs = model
    some = slice_depths(cfg, dep)
    some = [some[i] for i in np.unique(np.linspace(0, len(some) - 1, min(MAPS, len(some))).round().astype(int))]
    layers = [int(np.argmin(np.abs(dep - z))) for z in some]
    inside = _inside(stations, lon, lat, 1, False)[:, :, 0]
    errors = grid_model(np.c_[np.repeat(nodes, len(dep), axis=0), np.tile(dep, len(nodes)), sd.ravel()])
    images = [finer(lon, lat, vs[:, :, k]) for k in layers] + [finer(*errors[:2], errors[3][:, :, k]) for k in layers]
    ranges = [style.velocity_range(vs[:, :, k][inside]) for k in layers] + [error_range(sd[:, layers])] * len(layers)

    def dots(panel, canvas, region, projection):
        if panel >= len(some):
            canvas.fig.plot(x=nodes[:, 0], y=nodes[:, 1], style="c0.06c", fill="gray20", region=region,
                            projection=projection)  # fmt: skip

    n = len(some)
    maps.panels(
        cfg,
        images,
        ["%s, %g km" % (name, z) for name in (VS[cfg["data"]["wave"]], "Error") for z in some],
        stations,
        step.fig("errors"),
        [style.VELOCITY] * n + [style.AMOUNT] * n,
        ranges,
        [maps.colorbar_ticks(*r) for r in ranges],
        ["%s (km/s)" % VS[cfg["data"]["wave"]]] * n + ["Error of %s (%%)" % VS[cfg["data"]["wave"]]] * n,
        ncol=n,
        overlay=dots,
        log=step.say,
    )


def finer(lon, lat, v):
    """v [lon, lat] on a finer grid -> its (longitudes, latitudes, values): bilinear, and linear in triangles where a
    corner of a cell is missing; NaN outside the nodes that have a value."""
    at = np.meshgrid(np.linspace(lon[0], lon[-1], 121), np.linspace(lat[0], lat[-1], 121), indexing="ij")
    at = tuple(x.ravel() for x in at)
    fine = RegularGridInterpolator((lon, lat), v)(at)
    i, j = np.nonzero(np.isfinite(v))
    return *at, np.where(np.isfinite(fine), fine, LinearNDInterpolator(np.c_[lon[i], lat[j]], v[i, j])(at))


def section(cfg, step, model, stations, nodes, sd):
    lon, lat, dep, vs = model
    _, a, b = maps.clip_section_line(maps.section_lines(stations, line=True)[0], lon, lat)
    scale = np.array(geo.km_per_degree(0.5 * (a[1] + b[1])))
    length = float(np.hypot(*(np.subtract(b, a) * scale)))

    def distance(points):
        return (np.asarray(points) - a) * scale @ (np.subtract(b, a) * scale) / length

    _, z, values = style.along(lon, lat, dep, vs, a, b, dep[-1])
    at, same = np.unique(distance(nodes).round(3), return_inverse=True)  # nodes side by side: their mean
    sd = np.array([sd[same.ravel() == k].mean(axis=0) for k in range(len(at))])
    fine = np.linspace(at[0], at[-1], 500)
    errors = RegularGridInterpolator((at, dep), sd)(tuple(np.meshgrid(fine, z, indexing="ij")))

    style.apply(9)
    ve = maps.exaggeration(length, dep[-1])
    fig, axes, bars = style.sheet(2, 1, dep[-1] * ve / length, bars=(0,), between=0.2)
    marks = distance([(s["lon"], s["lat"]) for s in stations.values()])
    vs_range = cfg["plots"]["vs_range_kms"] or style.velocity_range(values)
    along = np.linspace(0, length, len(values))
    vs_name = VS[cfg["data"]["wave"]]
    for ax, bar, x, v, cmap, limits, label, letter, text in (
        (axes[0, 0], bars[0, 0], along, values, style.VELOCITY, vs_range, "%s (km/s)" % vs_name, "a", vs_name),
        (
            axes[1, 0],
            bars[1, 0],
            fine,
            errors,
            style.AMOUNT,
            error_range(sd),
            "Error of %s (%%)" % vs_name,
            "b",
            "Error of " + vs_name,
        ),
    ):
        im = style.section_panel(ax, x, z, v, cmap, limits, name="", stations=marks if letter == "a" else None)
        ax.set_xlim(0, length)
        style.colorbar(im, bar, label, extend="max" if letter == "b" else "both")
        style.title(ax, letter, text + (", V.E. %g:1" % ve if ve > 1 and letter == "a" else ""))
    grid = np.meshgrid(at, dep)
    axes[1, 0].plot(*(g.ravel() for g in grid), ".", color=style.INK, ms=2.2, mew=0)
    axes[0, 0].tick_params(labelbottom=False)
    axes[1, 0].set_xlabel("Distance along the line (km)")
    style.save(fig, step.fig("errors"), int(cfg["plots"]["dpi"]))
