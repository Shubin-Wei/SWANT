"""Recovery test (swant checker --recover, --only, --without): the model of swant inv, or that model with or without one
of its anomalies, as the true model of a synthetic test on the paths and periods of the inversion.

The true model, at the nodes the inversion updates:
  --recover        the final model of swant inv;
  --only BOX       the final model at the nodes in the box (its faces included), the starting model at the others;
  --without BOX    the starting model at the nodes in the box, the final model at the others.
The outer boundary and the half-space, which swant inv keeps as they are in the starting model, stay so.  Travel times,
noise and inversion are those of the checkerboard (checker).

What each can show (Rawlinson & Spakman 2016, section 2.5, viii, and section 3.6): a model that came out of the inversion
is made of what the data and the regularization let through, so --recover gives almost the same model back whether or not
it is true.  An anomaly taken out (--without) that comes back is made by the rest of the model, an artefact of the
resolution; the paper recommends this kind of test.  The box should be as wide as the anomaly, or what is left at its
sides comes back inside, but must leave out the neighbour it may be smeared from: with both in it neither comes back.
--only is the opposite case, as a spike test with the shape of the anomaly.

Results in OUTPUT/5_checker_recover, 5_checker_only_BOX or 5_checker_without_BOX, with _waves at the end for --waves:
data/ (the figures in figures/):
  model.csv      as for the checkerboard: lon, lat, depth, true and recovered dVs (% of the starting model), DWS
  recovery.csv   as for the checkerboard; NaN at a depth where the true model has no anomaly
  box.csv        --only and --without: the box, its nodes, those with data, and the mean dVs (%) of the latter in the
                 model of swant inv, in the true and in the recovered model
"""

import os
import shutil

import numpy as np

from ..config import ConfigError, check_inv, check_level_ground
from ..step import Step, data_dir, need
from . import checker, dsurf_input
from .run import DIR as INV_DIR
from .run import PROJECT, model_table

BOX_COLUMNS = ("west", "east", "south", "north", "top_km", "bottom_km", "nodes", "nodes_with_data",
               "inversion_dvs_percent", "true_dvs_percent", "dvs_percent")  # fmt: skip
NOTES = {
    "recover": "the model of swant inv holds only what the data and the regularization let through, already smoothed, so"
    " it comes back almost unchanged whether or not it is true: a good recovery does not show that the model is right."
    " --without a box asks more",
    "only": "an anomaly that comes back is one the paths can show; it was already smoothed by the inversion, a sharper or"
    " stronger one in the ground may look the same, and a good recovery does not show that it is there",
    "without": "what comes back in the box is made by the rest of the model, through the paths and the regularization; what"
    " does not is not made by the rest, which does not show that it is there. To ask whether an anomaly is smeared from"
    " a neighbour, leave the neighbour out of the box: with both in it neither comes back. The box should be as wide as the"
    " anomaly: what is left of it at the sides comes back inside",
}


def folder(kind, box=None, waves=False):
    where = "" if box is None else "_lon%.10gto%.10g_lat%.10gto%.10g_%.10gto%.10gkm" % tuple(box)
    return "5_checker_%s%s%s" % (kind, where, "_waves" * waves)


def in_box(nodes, box):
    """The nodes (lon, lat, depth, ...) in the box (west, east, south, north, top, bottom), its faces included."""
    low, high = np.reshape(box, (3, 2)).T
    at = np.round(nodes[:, :3], 5)  # the digits of the model files
    return ((at >= low) & (at <= high)).all(axis=1)


def true_model(start, final, taken):
    """Vs [depth, lon, lat] of the true model: start, that of the starting model, with the values final of the inverted
    nodes (the order of DSurfTomo's model files) at those taken."""
    vs = np.array(start, float)
    inner = vs[:-1, 1:-1, 1:-1]
    inner[:] = np.where(taken, final, inner.ravel()).reshape(inner.shape)
    return vs


def check_box(box, nodes, inside, seen):
    """ConfigError unless the box is one and holds nodes with data (seen)."""
    if not all(a < b for a, b in np.reshape(box, (3, 2))):
        raise ConfigError("swant checker: a box is WEST EAST SOUTH NORTH TOP BOTTOM, each pair increasing")
    if not inside.any():
        spans = [v for k in range(3) for v in (nodes[:, k].min(), nodes[:, k].max())]
        raise ConfigError(
            "swant checker: no node of the inversion in the box; the nodes lie at longitudes %.5f to %.5f, latitudes"
            " %.5f to %.5f and depths %g to %g km (4_inv/data/vs_model.csv)" % tuple(spans)
        )
    if not (inside & seen).any():
        raise ConfigError("swant checker: none of the %d nodes in the box has data in swant inv" % inside.sum())


def run(cfg, only=None, without=None, waves=False):
    check_inv(cfg)
    if waves:
        check_level_ground(cfg, "swant checker --waves")
    given = [(kind, box) for kind, box in (("only", only), ("without", without)) if box is not None]
    kind, box = given[0] if given else ("recover", None)
    src = data_dir(cfg, INV_DIR, PROJECT)
    need(cfg, INV_DIR, PROJECT, "DSurfTomo.inMeasure.dat")
    nodes, dws = model_table(src, "DSurfTomo.inMeasure.dat")
    inside = np.ones(len(nodes), bool) if box is None else in_box(nodes, box)
    if box is not None:  # before the step, which would remove the figures of its last run
        check_box(box, nodes, inside, checker.counted(np.c_[nodes, nodes[:, 3], dws], **near(cfg, src)))
    with Step(cfg, folder(kind, box, waves), ["data", "inv", "checker", "cores"]) as step:
        test = checker.prepare(step, cfg, src)
        true = true_model(test.project.vs, nodes[:, 3], ~inside if kind == "without" else inside)
        np.savetxt(os.path.join(test.folder, "MOD.true"), true.reshape(-1, true.shape[-1]), fmt="%.5f")
        sd = checker.noise_file(cfg, src, test.folder)
        what = {"recover": "the model of swant inv", "only": "only the anomaly in the box", "without": "the model of"
                " swant inv without the anomaly in the box"}[kind]  # fmt: skip
        step.say("true model: %s; %s" % (what, checker.noise_text(cfg, sd)))
        m = checker.invert(step, cfg, test, waves)
        checker.write_rows(step, m)
        rec = checker.recovery(m, **test.near)
        checker.write_recovery(step, rec)
        checker.say_recovery(step, rec)
        if box is not None:
            base = np.interp(nodes[:, 2], test.depths, test.start)
            write_box(step, box, inside, inside & checker.counted(m, **test.near), 100 * (nodes[:, 3] / base - 1), m)
        step.say("NOTE: " + NOTES[kind])
        shutil.rmtree(test.folder)
        step.draw()


def near(cfg, src):
    """The arguments of checker.counted, before there is a project of the test."""
    from ..plotting.inv_figures import surfdata_stations

    if cfg["data"]["array"] != "line":
        return {}
    c = dsurf_input.read_control(os.path.join(src, "DSurfTomo.in"))
    return dict(stations=surfdata_stations(src), grid=dict(dvxd=float(c.dvxd), dvzd=float(c.dvzd)))


def write_box(step, box, inside, used, found, m):
    """box.csv and its numbers: the means over the nodes used, those in the box with data; found: dVs (%) of swant inv."""
    means = [float(np.mean(v[used])) for v in (found, m[:, 3], m[:, 4])]
    with open(step.path("box.csv"), "w") as fh:
        fh.write(",".join(BOX_COLUMNS) + "\n")
        fh.write(",".join(["%.10g" % v for v in (*box, inside.sum(), used.sum())] + ["%.3f" % v for v in means]) + "\n")
    step.number("nodes in the box, those with data", "%d, %d" % (inside.sum(), used.sum()))
    for name, v in zip(("model of swant inv", "true model", "recovered model"), means):
        step.number("mean dVs in the box, %s (%%)" % name, round(v, 2) + 0.0)  # not -0.0
