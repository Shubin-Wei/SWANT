"""Choice of the smoothing weight (swant lcurve): the L-curve (Hansen 1992, SIAM Review 34, 561-580).

The inversion of swant inv (its starting model, grid, data and every setting but inv.weight) is run again for each
weight given; for each final model the rms relative travel-time residual, (obs - pred) / obs, and the rms roughness
of its relative perturbation from the starting model, |D (m - m0) / m0| / sqrt(n) (D the same smoothing operator used
in the inversion), are written and drawn on logarithmic axes. The residual uses all travel times. A weight too small
fits the noise with a rough model, one too large smooths away what the data require; the corner of the curve between
the two branches is the usual choice (Hansen & O'Leary 1993, SIAM J. Sci. Comput. 14, 1487-1503).  It is looked for
with the triangle method, made for a few points (Castellanos, Gomez & Guerra 2002, Appl. Numer. Math. 43, 359-373),
which finds none on a curve without a sharp bend; no weight is then recommended.  A weight whose residual and roughness
are both larger than another's is left out: it did not reach its regularized solution.  Both terms are relative, so the
weight does not depend on the size of the array, but the noise of the data still sets it.

Results in OUTPUT/5_lcurve/data (the figure in its figures/):
  lcurve.csv    weight, rms relative residual of the final model over the travel times every weight kept, rms
                relative roughness, travel times this weight kept, angle of the bend (degrees; corner_angles)
"""

import os
import shutil

import numpy as np

from .. import resources
from ..step import Step, data_dir, need
from ..steps import STEPS
from . import dsurf_input
from . import project as P
from .model_regularization import VERTICAL_RATIO, smoothing_operator, smoothing_scale
from .run import DIR as INV_DIR
from .run import PROJECT

FOLDER = STEPS["lcurve"].folder
LARGEST_ANGLE = 157.5  # degrees, 7 pi / 8: a blunter bend is no corner (Castellanos et al. 2002)
WEIGHTS = (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)  # a factor of 2-2.5 apart over two decades around the default 0.15


def roughness(pdir):
    """rms of D (m - m0) / m0 over the inverted nodes: the final model (DSurfTomo.inMeasure.dat) against MOD."""
    pr = dsurf_input.read_project(pdir)
    c = pr.control
    m0 = np.asarray(pr.vs[:-1, 1:-1, 1:-1], np.float64).ravel()
    m = np.loadtxt(os.path.join(pdir, "DSurfTomo.inMeasure.dat"), ndmin=2)[:, 3]  # the same node order
    rows, cols, vals, n_smooth = smoothing_operator(
        c.nx - 2, c.ny - 2, c.nz - 1, z_ratio=VERTICAL_RATIO, depths=pr.depths, h_scale=smoothing_scale(pr)
    )
    u = (m - m0) / np.maximum(m0, 1e-6)
    du = np.zeros(n_smooth)
    np.add.at(du, rows, vals.astype(np.float64) * u[cols])
    return float(np.sqrt(np.sum(du**2) / m.size))


def residuals(pdir):
    """Relative residuals (obst - dsyn) / obst of the final model and which travel times it kept."""
    last = np.loadtxt(os.path.join(pdir, "residualLast.dat"), ndmin=2)
    return (last[:, 2] - last[:, 1]) / np.maximum(last[:, 2], 1e-6), last[:, 5] > 0


def dominated(x, y):
    """Points with both a larger misfit x and a larger roughness y than another point.  The regularized solutions
    trade one for the other, the misfit rising and the roughness falling with the weight (Hansen 1992); a dominated
    point is an inversion that did not reach its regularized solution (at a small weight the iterations of the
    nonlinear problem fit the noise and the ray paths it bends)."""
    return np.array([np.any((x < x[i]) & (y < y[i])) for i in range(len(x))])


def corner_angles(x, y):
    """Triangle method: at every point A of the curve (log x, log y) the smallest angle (degrees) between a point before
    it and the last point, of the triangles that turn like the corner of an L; NaN at the ends, at dominated points
    and where no triangle does."""
    on = np.flatnonzero(~dominated(x, y))
    p = np.c_[np.log10(x[on]), np.log10(y[on])]
    out = np.full(len(x), np.nan)
    for i in range(1, len(p) - 1):
        before, after = p[:i] - p[i], p[-1] - p[i]
        turn = before[:, 1] * after[0] - before[:, 0] * after[1]
        cosine = before @ after / (np.hypot(*before.T) * np.hypot(*after))
        if (turn > 0).any():
            out[on[i]] = np.degrees(np.arccos(np.clip(cosine[turn > 0].max(), -1, 1)))
    return out


def corner(angles):
    """Index of the sharpest of corner_angles, None if it is not below LARGEST_ANGLE."""
    return int(np.nanargmin(angles)) if (angles < LARGEST_ANGLE).any() else None


def run(cfg, weights=None):
    from .. import config as C

    C.check_inv(cfg)
    weights = sorted(float(w) for w in (WEIGHTS if weights is None else weights))
    if len(set(weights)) < 3 or not 0 < weights[0] <= weights[-1] < np.inf or len(set(weights)) < len(weights):
        raise C.ConfigError("swant lcurve --weights: at least three different positive weights")
    src = data_dir(cfg, INV_DIR, PROJECT)
    need(cfg, INV_DIR, PROJECT, "DSurfTomo.inMeasure.dat")
    with Step(cfg, FOLDER, ["data", "inv", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s); weights %s" % (n_cores, how, ", ".join("%g" % w for w in weights)))
        pr = dsurf_input.read_project(src)
        c = pr.control
        g = dict(nx=c.nx, ny=c.ny, goxd=float(c.goxd), gozd=float(c.gozd), dvxd=float(c.dvxd), dvzd=float(c.dvzd))
        rows = []
        from . import dsurf_main
        from .run import Progress

        for w in weights:
            pdir = step.path("weight_%g" % w)
            if os.path.isdir(pdir):
                shutil.rmtree(pdir)
            os.makedirs(pdir)
            for f in ("surfdata.dat", "MOD"):
                shutil.copy(os.path.join(src, f), pdir)
            inv = dict(cfg["inv"], vs_min=float(c.minvel), vs_max=float(c.maxvel), weight=w, damping=float(c.damp))
            inv.update(iterations=c.maxiter, outlier_mad=float(c.threshold))
            periods = dict(phase=list(c.periods_rc), group=list(c.periods_rg))
            P.write_control(os.path.join(pdir, "DSurfTomo.in"), g, c.nz, c.nsrc, inv, periods, wave=c.wave)
            step.say("weight %g:" % w)
            dsurf_main.run(
                pdir, "DSurfTomo.in", n_cores, screen=Progress(step.say), write_iterations=False, vp_vs=P.vp_vs(cfg)
            )
            res, kept = residuals(pdir)
            rows.append((w, res, kept, roughness(pdir)))
            step.say(
                "  weight %g: rms relative residual %.4g (the %d travel times kept), rms relative roughness %.4g"
                % (w, np.sqrt(np.mean(res[kept] ** 2)), kept.sum(), rows[-1][3])
            )
            shutil.rmtree(pdir)
        common = np.logical_and.reduce([r[2] for r in rows])
        step.say("travel times kept by every weight: %d of %d" % (common.sum(), common.size))
        a = np.array([(w, np.sqrt(np.mean(res[common] ** 2)), rough, kept.sum()) for w, res, kept, rough in rows])
        angles = corner_angles(a[:, 1], a[:, 2])  # x the misfit, y the roughness, the weights increasing
        np.savetxt(
            step.path("lcurve.csv"),
            np.c_[a, angles],
            fmt=("%g", "%.6g", "%.6g", "%d", "%.1f"),
            delimiter=",",
            header="weight,rms_relative_residual,rms_relative_roughness,kept,angle_degrees",
            comments="",
        )
        k = corner(angles)
        off = dominated(a[:, 1], a[:, 2])
        if off.any():
            step.say(
                "left out of the corner search (a larger residual and roughness than another weight: not converged "
                "to its regularized solution): weight %s" % ", ".join("%g" % w for w in a[off, 0])
            )
        if k is not None:
            step.say("corner of the L-curve: weight %g (angle %.0f degrees)" % (a[k, 0], angles[k]))
            step.number("weight at the corner", float(a[k, 0]))
        else:
            step.say(
                "no corner: no bend of the L-curve is sharper than %g degrees (angle_degrees in lcurve.csv), so it does not"
                " recommend a weight" % LARGEST_ANGLE
            )
            step.number("weight at the corner", "none")
        from ..plotting import inv_figures

        inv_figures.lcurve(cfg, step)
