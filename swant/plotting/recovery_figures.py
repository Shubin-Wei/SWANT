"""Figures of swant checker --recover, --only and --without (5_checker_*/figures/checker), from data/model.csv and
box.csv, in the same colours: the true model above what came back of it.

checker   sections: along a line array, or from west to east through the middle of the box
maps      an areal array: both at ROW depths in each figure (maps_2 ...); without a box (--recover) they are in checker"""

import os

import numpy as np

from ..inversion.project import VS, grid_model
from ..inversion.recovery_test import BOX_COLUMNS
from . import colours, maps
from .inv_figures import drawn, inversion_stations, sheets, slice_depths, tracks
from .sections import Section, sections

ROW = 3  # depths side by side
KINDS = ("5_checker_recover", "5_checker_only", "5_checker_without")  # the folders
NAMES = ("True model", "Recovered")


def make(cfg, step):
    m = np.loadtxt(step.path("model.csv"), delimiter=",", skiprows=1, ndmin=2)
    box = read_box(step.path("box.csv"))
    m = m[drawn(cfg, m[:, 2]) | (m[:, 2] <= (box[5] if box is not None else 0))]
    models = [grid_model(np.c_[m[:, :3], m[:, k]]) for k in (3, 4)]
    sta = inversion_stations(cfg)
    look = colours.CHANGE, change_range(models, box)
    label = "@~D@~%s (%%)" % VS[cfg["data"]["wave"]]
    is_line = cfg["data"]["array"] == "line"
    if is_line or box is not None:
        line = tracks(cfg, sta, models[0])[0] if is_line else through(box, sta)
        rows = [Section(line, v, *look, label, name) for v, name in zip(models, NAMES)]
        with step.figure("checker"):
            sections(cfg, rows, sta, step.fig("checker"), where=False, contours=False, log=step.say)
    if is_line:
        return
    lon, lat, dep, _ = models[0]
    for file, depths in sheets("checker" if box is None else "maps", depths_shown(cfg, dep, box), ROW):
        panels = [(what, model[3], z) for what, model in zip(NAMES, models) for z in depths]
        layers = [(lon, lat, v[:, :, int(np.argmin(np.abs(dep - z)))]) for _, v, z in panels]
        names = ["%s, %g km" % (what, z) for what, _, z in panels]
        with step.figure(file):
            maps.panels(cfg, layers, names, sta, step.fig(file), *look, label, ncol=len(depths), one_bar=True,
                        log=step.say)  # fmt: skip


def read_box(path):
    """(west, east, south, north, top, bottom) of box.csv; None: --recover has no such file."""
    return np.loadtxt(path, delimiter=",", skiprows=1)[: len(BOX_COLUMNS[:6])] if os.path.exists(path) else None


def through(box, sta):
    """The line from west to east through the middle of the box, as long as the stations reach."""
    lon, lat = [s["lon"] for s in sta.values()], (box[2] + box[3]) / 2
    return maps.inside_hull(("A", (min(lon), lat), (max(lon), lat)), sta)


def change_range(models, box):
    """Colours symmetric about 0 to the 98th percentile of the size of the anomalies of both models, in steps of 5 %; with
    a box, of those at its depths: shallow ones are often much stronger."""
    dep = models[0][2]
    at = slice(None) if box is None else (dep >= box[4]) & (dep <= box[5])
    size = np.abs([v[:, :, at] for *_, v in models])
    top = 5 * float(np.ceil(np.percentile(size[size > 0.01], 98) / 5))  # below 0.01 %: the digits of the files
    return -top, top


def depths_shown(cfg, dep, box):
    """The depths of the figure slices of swant inv; when none of them is in the box, the one nearest to the middle node
    of the box gives way to that node."""
    depths = slice_depths(cfg, dep)
    if box is None or cfg["plots"]["slice_depths_km"] or any(box[4] <= z <= box[5] for z in depths):
        return depths
    held = dep[(dep >= box[4]) & (dep <= box[5])]
    middle = float(held[len(held) // 2])
    depths[int(np.argmin(np.abs(np.array(depths) - middle)))] = middle
    return depths
