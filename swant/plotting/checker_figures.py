"""Figure of swant checker (5_checker_*/figures/checker.png), from data/model.csv: the input checkerboard and the recovered
one at the slice depths; a line array: along the line (GMT).  The figures of swant checker --joint: joint_figures."""

import numpy as np

from ..inversion.project import VS, grid_model
from . import joint_figures, maps
from .inv_figures import MAX_SLICES, inversion_stations, slice_depths


def make(cfg, step):
    if step.folder.startswith("5_checker_joint"):
        joint_figures.checker(cfg, step)
        return
    m = np.loadtxt(step.path("model.csv"), delimiter=",", skiprows=1, ndmin=2)
    true, found = 3, 4  # columns: perturbations in % of the starting model
    dep = np.unique(m[:, 2])
    zs = slice_depths(cfg, dep)[: MAX_SLICES - 1]
    layers, labels = [], []

    def lay(column, zk):
        at = np.abs(m[:, 2] - zk) < 1e-4
        return m[at, 0], m[at, 1], m[at, column]

    inputs, seen = [], []
    for zk in zs:  # one input panel per distinct pattern (two when the sign is reversed below a depth)
        v = lay(true, zk)[2]
        if not any(np.corrcoef(v, s0)[0, 1] > 0.9 for s0 in seen):
            seen.append(v)
            inputs.append(zk)
    zs = zs[: 4 * int(np.ceil((len(zs) + len(inputs)) / 4)) - len(inputs)] if len(zs) + len(inputs) > 4 else zs
    for i, zk in enumerate(inputs):
        layers.append(lay(true, zk))
        labels.append("Input" if len(inputs) == 1 else "Input, %g km" % zk)
    for zk in zs:
        layers.append(lay(found, zk))
        labels.append("%g km" % zk)
    amp = 100 * float(cfg["checker"]["amplitude"])
    r = 5 * np.ceil(amp / 5)
    sta = inversion_stations(cfg)
    is_line = cfg["data"]["array"] == "line"
    label = "@~D@~%s (%%)" % VS[cfg["data"]["wave"]]
    lines = maps.section_lines(sta, line=is_line)
    if is_line:  # a line array: the input and the recovered checkerboard along the line
        models = [grid_model(np.c_[m[:, :3], m[:, column]]) for column in (true, found)]
        lines = [maps.clip_section_line(ln, *models[0][:2]) for ln in lines]
        try:
            maps.sections(
                cfg,
                models,
                sta,
                lines * 2,
                (-r, r),
                step.fig("checker"),
                zmax=dep[-1],
                cpt=maps.G.CHECK_CPT,
                reverse=True,
                label=label,
                contours=False,
                titles=["Input", "Recovered"],
                log=step.say,
            )
        except Exception as exc:
            step.say("  figures/checker.png (line sections) not drawn: %s: %s" % (type(exc).__name__, exc))
        return
    try:
        maps.panels(
            cfg,
            layers,
            labels,
            sta,
            step.fig("checker"),
            maps.G.CHECK_CPT,
            (-r, r),
            "a%gf%g" % (r / 2, r / 10),
            label,
            ncol=4,
            show_stations=True,
            reverse=True,
            log=step.say,
        )
    except Exception as exc:
        step.say("  figures/checker.png (depth maps) not drawn: %s: %s" % (type(exc).__name__, exc))
