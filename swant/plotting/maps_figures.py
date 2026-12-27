"""Figures of swant maps (5_maps/figures), from the files in its data/; KIND: phase or group.

KIND_velocity    an areal array: the velocity map of every period, each with its own colour range, blank outside the
                 stations, up to six in a figure (KIND_velocity_2 ...); a line array: the velocity along the line for
                 every period, the short ones above (as Qiu et al. 2021, fig. 7)
KIND_resolution  the horizontal resolution of the same maps: two standard deviations of the Gaussian that fits the
                 averaging kernel of a node (Lin et al. 2008, fig. 11); not for a line array

How well the maps fit, and the resolution of each period, are in data/fit.csv.
"""

import numpy as np

from ..inversion.project import grid_model
from ..inversion.run import read_table
from . import colours, maps, style
from .inv_figures import sheets, tracks
from .sections import Section, sections


def make(cfg, step):
    table = read_table(step.path("maps.csv"), ("velocity",))
    lon_lat = np.loadtxt(step.path("stations.csv"), delimiter=",", skiprows=1)
    stations = {k: dict(lon=lon, lat=lat) for k, (lon, lat) in enumerate(lon_lat)}
    draw = period_section if cfg["data"]["array"] == "line" else period_maps
    for kind in np.unique(table["velocity"]):
        draw(cfg, step, table[table["velocity"] == kind], kind, stations)


def named(periods):
    """The periods as text: "10 s", or their frequencies, "5 Hz"."""
    long = style.by_period(1 / periods)
    return ["%g %s" % (float("%.3g" % (t if long else 1 / t)), "s" if long else "Hz") for t in periods]


def period_maps(cfg, step, table, kind, stations):
    periods = np.unique(table["period_s"])
    names = dict(zip(periods, named(periods)))
    for name, some in sheets("", periods):
        rows = [table[table["period_s"] == t] for t in some]
        for column, figure, look, label in (
            ("v_kms", "velocity", colours.velocity(cfg), "%s velocity (km/s)" % kind.capitalize()),
            ("resolution_km", "resolution", colours.RESOLUTION, "Resolution length (km)"),
        ):
            layers, limits = [], []
            for t in rows:
                lon, lat, _, v = grid_model(np.c_[t["lon"], t["lat"], np.zeros(len(t)), t[column]])
                layers.append((lon, lat, v[:, :, 0]))
                under = t[column][np.isfinite(t["resolution_km"])]
                spread = (
                    maps.velocity_range
                    if column == "v_kms"
                    else lambda v: maps.rounded_range(*np.percentile(v, (2, 98)))
                )
                limits.append(spread(under))
            out = "%s_%s%s" % (kind, figure, name)
            with step.figure(out):
                titles = [names[t] for t in some]
                maps.panels(
                    cfg, layers, titles, stations, step.fig(out), [look] * len(rows), limits, label, log=step.say
                )


def period_section(cfg, step, table, kind, stations):
    """The velocity along the line against the period, on a logarithmic axis like the depths the periods sense."""
    periods = np.unique(table["period_s"])
    down = np.log10(periods / periods[0])
    lon, lat, _, v = grid_model(np.c_[table["lon"], table["lat"], table["period_s"], table["v_kms"]])
    limits = maps.velocity_range(table["v_kms"][np.isfinite(table["resolution_km"])])
    label = "%s velocity (km/s)" % kind.capitalize()
    (line,) = tracks(cfg, stations, (lon, lat))
    text = named(periods)
    if len(periods) == 1:  # one band of colours
        down, v = np.array([0.0, 1.0]), np.repeat(v, 2, axis=2)
    axis = (
        ("Period (s)" if text[0].endswith("s") else "Frequency (Hz)"),
        {z: t.split()[0] for z, t in zip(down if len(periods) > 1 else [0.5], text)},
    )
    with step.figure("%s_velocity" % kind):
        rows = [Section(line, (lon, lat, down, v), colours.velocity(cfg), limits, label)]
        out = step.fig("%s_velocity" % kind)
        sections(cfg, rows, stations, out, where=False, axis=axis, log=step.say)
