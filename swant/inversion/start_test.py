"""How much the final model depends on the starting model (swant starts).

The inversion of swant inv is run again from three other starting models, with the same data, grid and settings: its own
starting model with every Vs a given percentage higher, the same percentage lower, and a straight line from its surface
to its half-space.  The four final models are compared depth by depth.  Repeating the inversion from different starting
models is what Foti et al. (2018) recommend for surface waves; for this 3-D inversion Fang et al. (2015) changed the
starting model along with the noise, and Xie et al. (2021) took faster, slower and linear ones and compared the average
velocities of each depth before and after the inversion, as here.  No common size of the change was found in the
literature.

The half-space is not inverted, so its velocity is that of each starting model, and the nodes above it make up for it.  For Love waves it is never below that
of swant inv: they exist only while they are slower than it (start_model.love_half_space).

What the four models share stays hidden: errors of the velocities, and what the smoothing and the depth nodes make of a
structure.  In synthetic examples the spread did not show where, at one depth, the model was further from the truth;
only its value for a depth is given.

Results in OUTPUT/5_starts/data (the figure in its figures/):
  starts.csv    per depth: nodes counted (with data; for a line array near a station), the starting models, the mean of
                each final model over these nodes, and the standard deviation among the four in percent of their mean,
                of the starting models and of the final ones (median over the nodes)
  fits.csv      rms relative travel-time residual of each final model (of the travel times it kept, %)
"""

import os
import shutil

import numpy as np

from .. import resources
from ..config import VS_LIMIT, ConfigError, check_inv
from ..step import Step, data_dir, need
from ..steps import STEPS
from . import dsurf_input
from . import project as P
from .checker import counted
from .lcurve import residuals
from .run import DIR as INV_DIR
from .run import PROJECT, Progress, at_limits, model_table

FOLDER = STEPS["starts"].folder
CHANGE = 10.0  # percent
NAMES = ("own", "faster", "slower", "linear")


def starting_models(z, vs, change, wave):
    """[NAMES, depths]: the starting models, from vs of swant inv at the depths z."""
    fast, slow = (vs * (1 + sign * change / 100) for sign in (1, -1))
    if wave == "love":
        slow[-1] = vs[-1]
    return np.array([vs, fast, slow, np.interp(z, z[[0, -1]], vs[[0, -1]])])


def by_depth(depth, final, z, starts):
    """Table of starts.csv.  depth [n]: of the nodes counted; final [4, n]: their Vs; starts [4, len(z)] at the depths z."""
    rows = []
    for d in np.unique(depth):
        v, start = final[:, depth == d], starts[:, np.argmin(np.abs(z - d))]
        rows.append((d, v.shape[1], *start, *v.mean(axis=1), _spread(start), np.median(_spread(v))))
    return np.array(rows)


def _spread(v):
    return 100 * v.std(axis=0) / v.mean(axis=0)


def run(cfg, change=CHANGE):
    from ..plotting.inv_figures import surfdata_stations
    from . import dsurf_main

    check_inv(cfg)
    if not 0 < change < 100:
        raise ConfigError("swant starts --change %g: a percentage above 0 and below 100" % change)
    src = data_dir(cfg, INV_DIR, PROJECT)
    need(cfg, INV_DIR, PROJECT, "DSurfTomo.inMeasure.dat")
    pr = dsurf_input.read_project(src)
    c, z = pr.control, np.asarray(pr.depths, float)
    starts = starting_models(z, np.asarray(pr.vs[:, 0, 0], float), change, c.wave)
    if starts.max() > VS_LIMIT:
        raise ConfigError("swant starts --change %g: a starting model of %.3g km/s; the inversion takes at most %g km/s"
            % (change, starts.max(), VS_LIMIT))  # fmt: skip
    with Step(cfg, FOLDER, ["data", "inv", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        step.constant("change of the starting model (%)", change, "swant starts --change")
        nodes, dws = model_table(src, "DSurfTomo.inMeasure.dat")
        final, fits = [nodes[:, 3]], [_misfit(src)]
        for name, start in zip(NAMES[1:], starts[1:]):
            step.say("starting model %s: Vs %.3g-%.3g km/s" % (name, start.min(), start.max()))
            pdir = step.path(name)
            shutil.rmtree(pdir, ignore_errors=True)
            os.makedirs(pdir)
            P.copy_data(src, pdir)
            shutil.copy(os.path.join(src, "DSurfTomo.in"), pdir)
            P.write_model(os.path.join(pdir, "MOD"), z, start, dict(nx=c.nx, ny=c.ny))
            dsurf_main.run(
                pdir, "DSurfTomo.in", n_cores, screen=Progress(step.say), write_iterations=False, vp_vs=P.vp_vs(cfg)
            )
            final.append(model_table(pdir, "DSurfTomo.inMeasure.dat")[0][:, 3])
            fits.append(_misfit(pdir))
            if any(at_limits(pdir, final[-1])[1]):
                step.say("  note: nodes at inv.vs_min_kms or inv.vs_max_kms, which hold this model back")
            shutil.rmtree(pdir)
        line = cfg["data"]["array"] == "line"
        k = counted(np.c_[nodes[:, :3], nodes[:, [3, 3]], dws], surfdata_stations(src) if line else None,
            dict(dvxd=float(c.dvxd), dvzd=float(c.dvzd)))  # fmt: skip
        table = by_depth(nodes[k, 2], np.array(final)[:, k], z, starts)
        header = ["depth_km", "nodes", *("start_%s_kms" % n for n in NAMES), *("final_%s_kms" % n for n in NAMES)]
        header += ["start_spread_percent", "final_spread_percent"]
        np.savetxt(step.path("starts.csv"), table, ["%.4f", "%d"] + ["%.5f"] * 8 + ["%.2f"] * 2, ",",
            header=",".join(header), comments="")  # fmt: skip
        with open(step.path("fits.csv"), "w") as fh:
            fh.write("start,rms_relative_residual_percent\n")
            fh.writelines("%s,%.3f\n" % row for row in zip(NAMES, fits))
        for row in table:
            step.say(
                "  depth %.3g km: the starting models differ by %.2g %%, the final ones by %.2g %%"
                % (row[0], *row[-2:])
            )
        step.number("relative rms residual of the final models (%)", {n: round(f, 2) for n, f in zip(NAMES, fits)})
        step.number("standard deviation of the final models, largest of all depths (%)", round(table[:, -1].max(), 1))
        step.draw()


def _misfit(pdir):
    r, kept = residuals(pdir)
    return 100 * float(np.sqrt(np.mean(r[kept] ** 2)))
