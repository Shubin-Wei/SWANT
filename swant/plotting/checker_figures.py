"""Figure of swant checker (5_checker_*/figures/checker), from data/model.csv.  An areal array: the input checkerboard (one
map for either sign when it changes with depth) and what came back of it at the slice depths; a line array: both as
sections along the line.  The figures of swant checker --joint: joint_figures, of --recover, --only and
--without: recovery_figures."""

import os

import numpy as np

from ..inversion.joint_checker import PARAMETERS
from ..inversion.project import VS, grid_model
from . import colours, joint_figures, maps, recovery_figures
from .inv_figures import SLICES, drawn, inversion_stations, sheets, slice_depths, spread, tracks
from .sections import Section, sections


def make(cfg, step):
    if step.folder.startswith("5_checker_joint"):
        joint_figures.checker(cfg, step)
        return
    if step.folder.startswith(recovery_figures.KINDS):
        recovery_figures.make(cfg, step)
        return
    m = np.loadtxt(step.path("model.csv"), delimiter=",", skiprows=1, ndmin=2)
    label = "@~D@~%s (%%)" % VS[cfg["data"]["wave"]]
    with step.figure("checker"):
        draw(cfg, step, "checker", m, [("", 3, 4)], label)


def _recovery(step, name):
    """Slopes from recovery.csv as [(text, depth_km, slope)], empty when the table is missing."""
    path = step.path("recovery.csv")
    if not os.path.exists(path):
        return []
    tab = np.genfromtxt(path, delimiter=",", names=True, dtype=None, encoding="utf-8", ndmin=1)
    if "case" in tab.dtype.names:
        case = name.removeprefix("pattern_")
        tab = tab[tab["case"] == case]
        return [(PARAMETERS[str(r["parameter"])], float(r["depth_km"]), float(r["slope"])) for r in tab]
    return [("", float(r["depth_km"]), float(r["slope"])) for r in tab]


def _slope(rows, text, depth):
    for label, z, slope in rows:
        if label == text and abs(z - depth) <= 1e-3 and np.isfinite(slope):
            return slope
    return None


def draw(cfg, step, name, m, quantities, label, most=None):
    """The input and the recovered pattern of each of the quantities (its name, the columns of both in m); areal arrays:
    the depths of the figure slices of swant inv, or for several quantities a row of at most so many maps for each; more
    depths (plots.slice_depths_km) in further figures."""
    sta = inversion_stations(cfg)
    m = m[drawn(cfg, m[:, 2])]
    pairs = [(text, *(grid_model(np.c_[m[:, :3], m[:, k]]) for k in columns)) for text, *columns in quantities]
    top = 5 * float(np.ceil(np.abs(m[:, [columns[0] for _, *columns in quantities]]).max() / 5 - 0.01))
    look = colours.CHANGE, (-top, top), label
    title = lambda text, what: "%s, %s" % (text, what) if text else what[:1].upper() + what[1:]
    if cfg["data"]["array"] == "line":
        (line,) = tracks(cfg, sta, pairs[0][1])
        rows = [
            Section(line, model, *look, name=title(text, what))
            for text, *models in pairs
            for model, what in zip(models, ("input", "recovered"))
        ]
        sections(cfg, rows, sta, step.fig(name), where=False, contours=False, log=step.say)
        return
    dep = pairs[0][1][2]
    room = most - max(len(signs(true)) for _, true, _ in pairs) if most else SLICES
    depths = slice_depths(cfg, dep)
    if not cfg["plots"]["slice_depths_km"]:
        depths = spread(depths, room)
        if len(depths) < len(dep):
            shown = name, len(depths), len(dep), ", ".join("%g" % z for z in depths)
            step.say("  %s: maps at %d of the %d depths, %s km; others: plots.slice_depths_km" % shown)
    slopes = _recovery(step, name)
    for file, some in sheets(name, depths, room):
        layers, names = [], []
        for text, true, found in pairs:
            inputs = signs(true)
            for model, at, what in ((true, inputs, "input"), (found, some, "")):
                for z in at:
                    layers.append((*model[:2], model[3][:, :, int(np.argmin(np.abs(dep - z)))]))
                    depth = "" if what and len(inputs) == 1 else "%g km" % z
                    if not what:
                        s = _slope(slopes, text, z)
                        if s is not None:
                            depth = "%s, %.0f %%" % (depth, 100 * s)
                    names.append(title(text, ", ".join(filter(None, (what, depth)))) if what or text else depth)
        ncol = len(layers) // len(pairs) if len(pairs) > 1 else 3 if len(layers) <= 6 else 4
        maps.panels(cfg, layers, names, sta, step.fig(file), *look, ncol=ncol, one_bar=True, log=step.say)


def signs(model):
    """The first depth of either sign of the pattern in the model (lon, lat, depth, v)."""
    _, _, dep, v = model
    other = [z for k, z in enumerate(dep) if np.sum(v[:, :, k] * v[:, :, 0]) < 0]
    return [dep[0], *other[:1]]
