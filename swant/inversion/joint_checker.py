"""Checkerboard test of the joint inversion (swant checker --joint): how much of an anomaly of Vsv and of
gamma = Vsh / Vsv the travel times of both waves recover, and how much of one appears as the other.

Three true models are tested (Hu et al. 2020): the pattern p of swant checker (swant.inversion.checker: cell size,
--flip-depth, amplitude a = checker.amplitude) in both, Vsv = start x (1 + a p) and gamma = 1 + a p, in Vsv only, and in
gamma only.  The travel times of both waves are computed for the pairs and periods of the inversions, with Gaussian noise
as in swant checker: per period, the robust standard deviation of the residuals each wave is left with alone; the
two waves have different random numbers, the three models the same.  They are inverted as in swant joint, with its
starting model, weights of the waves, smoothing, damping and iterations: one Vs first, then Vsv and gamma.  A line array:
the four phases of the pattern of swant checker.

Results in OUTPUT/5_checker_joint_<size>km[_flip<depth>km]/data (OUTPUT: that of the Rayleigh waves):
  recovery.csv      per true model (case), parameter and depth, at the nodes where both waves have data (a line array:
                    near the stations, mean of the four phases): correlation of the recovered perturbation with the
                    pattern; slope, the share of the amplitude a that comes back: 1 is right for a parameter that has
                    the pattern, 0 for one that has not, where it is the share leaked from the other; rms_error_percent
                    of recovered - true; slope_min, slope_max over the phases
  model_<case>.csv  lon, lat, depth, true and recovered perturbation of Vsv (% of the starting model) and gamma (% of 1), DWS of each wave
                    (a line array: the unshifted pattern)
"""

import os

import numpy as np

from .. import resources
from ..step import Step
from . import checker, joint_run
from . import project as P
from .joint import INNER, JointInversion
from .run import PROJECT

CASES = {"both": (1, 1), "vsv": (1, 0), "gamma": (0, 1)}  # name: whether Vsv and gamma have the pattern
PARAMETERS = {"vsv": "Vsv", "gamma": "Vsh/Vsv"}
HEADER = "lon,lat,depth_km,true_dvsv_percent,dvsv_percent,true_dgamma_percent,dgamma_percent,dws_rayleigh,dws_love"


def folder(size, flip):
    return checker.folder(size, flip, "5_checker_joint")


def run(cfg, size, flip=None):
    from .. import config as C
    from ..plotting import inv_figures, joint_figures
    from ..plotting.maps import section_lines

    love = C.check_joint(cfg)
    C.check_checker(cfg, size, flip)
    data, projects, _, _, sigma = joint_run.open_runs(cfg, love)
    c = projects[0].control
    checker.check_size(size, c.dvxd)
    with Step(cfg, folder(size, flip), ["data", "inv", "joint", "checker", "cores"], love) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        for note in (joint_run.other_start(cfg, love), joint_run.outdated_note(cfg, love)):
            if note:
                step.say(note)
        g = {k: float(getattr(c, k)) for k in ("goxd", "gozd", "dvxd", "dvzd")}
        g.update(nx=c.nx, ny=c.ny)
        amplitude = float(cfg["checker"]["amplitude"])
        stations = inv_figures.surfdata_stations(os.path.join(data[0], PROJECT))
        is_line = cfg["data"]["array"] == "line"
        line = section_lines(stations, line=True)[0] if is_line else None
        shifts = checker.LINE_SHIFTS if is_line else (0.0,)
        noise = [checker.noise_sd(cfg, os.path.join(d, PROJECT))[1] for d in data]
        step.say(
            "checkerboard: cells %g km, +-%g %% of Vsv and of Vsh/Vsv%s; noise per period, Rayleigh %.3g-%.3g ms, Love"
            " %.3g-%.3g ms (checker.noise = %s)"
            % (
                size,
                100 * amplitude,
                "" if flip is None else ", sign reversed below %g km" % flip,
                *(1e3 * f(sd) for sd in noise for f in (np.min, np.max)),
                cfg["checker"]["noise"],
            )
        )
        j = JointInversion(projects, sigma, n_cores, P.vp_vs(cfg), step.say)
        near = dict(stations=stations, grid=g) if is_line else {}
        results = {}
        for case, has in CASES.items():
            runs = []
            for k, shift in enumerate(shifts):
                step.say("pattern in %s%s" % (_title(case), ", phase %d/%d" % (k + 1, len(shifts)) if is_line else ""))
                pattern, sign = checker.true_pattern(g, projects[0].depths, size, amplitude, line, flip, shift)
                m = invert(j, pattern * sign[:, None, None], has, noise, joint_run.gamma_terms(cfg))
                j.say = lambda text: None  # the iterations of the first inversion only
                runs.append(recovery(m, near))
                if k == 0:
                    formats = ["%.6f", "%.6f", "%.4f", *["%.3f"] * 4, "%.6g", "%.6g"]
                    np.savetxt(step.path("model_%s.csv" % case), m, formats, ",", header=HEADER, comments="")
            results[case] = np.array(runs)  # [phase, parameter, depth, column]
            report(step, case, results[case])
        write_recovery(step, results)
        joint_figures.checker(cfg, step)
        step.say(
            "NOTE: the test uses the inversion's own forward calculation and takes the ground to be as the theory of"
            " swant joint assumes; wrong azimuths, higher modes and directional noise do not show in it (docs/howto/checkerboard.md)"
        )


def _title(case):
    return " and ".join(name for name, has in zip(PARAMETERS.values(), CASES[case]) if has) + (
        "" if case == "both" else " only"
    )


def invert(j, pattern, has, noise, gamma_terms):
    """The columns of model_<case>.csv for the relative perturbation pattern [depth, y, x] of the parameters in has."""
    vsv = (j.start * (1 + has[0] * pattern)).astype(np.float32)
    j.observed = []
    for k, (p, times, sd) in enumerate(zip(j.projects, j.synthetic_times(vsv, 1 + has[1] * pattern), noise)):
        draws = np.random.default_rng(k).standard_normal(len(times))
        j.observed.append((times + draws * sd[p.measurements.row_periods() - 1]).astype(np.float32))
    one_vs, *_ = j.one_vs()
    vsv, gamma, state, _ = j.release(one_vs, *gamma_terms)
    lon, lat = joint_run.nodes(j.control)
    z, y, x = np.meshgrid(j.projects[0].depths[:-1], lon, lat, indexing="ij")
    true, start = 100 * pattern[INNER], j.start[INNER].astype(float)
    columns = [y, x, z, has[0] * true, 100 * (vsv[INNER] / start - 1), has[1] * true, 100 * (gamma[INNER] - 1)]
    return np.c_[tuple(q.ravel() for q in columns + joint_run.dws(state))]


def recovery(m, near):
    """[parameter, depth, (depth, nodes, correlation, slope, rms error)] of the columns m of model_<case>.csv."""
    pattern = m[:, 3] if m[:, 3].any() else m[:, 5]
    out = []
    for true, found in ((m[:, 3], m[:, 4]), (m[:, 5], m[:, 6])):
        q = np.c_[m[:, :3], pattern, found, m[:, 7:].min(axis=1)]  # as model_rows of swant checker
        table = checker.recovery(q, **near)
        used = checker.counted(q, **near)
        squares = [(found - true)[used & (np.abs(m[:, 2] - z) < 1e-4)] ** 2 for z in table[:, 0]]
        out.append(np.c_[table, [np.sqrt(np.mean(s)) if len(s) else np.nan for s in squares]])
    return np.array(out)


def report(step, case, runs):
    """The recovery of one true model in the log, and the median over the depths in the summary."""
    mean = runs.mean(axis=0)
    for i, row in enumerate(mean[0]):
        texts = [
            "%s: slope %.2f%s, correlation %.2f, rms error %.1f %%"
            % (name, q[i, 3], " (%.2f to %.2f)" % (lo, hi) if len(runs) > 1 else "", q[i, 2], q[i, 4])
            for name, q, lo, hi in zip(PARAMETERS.values(), mean, runs[:, :, i, 3].min(0), runs[:, :, i, 3].max(0))
        ]
        step.say("  depth %.3f km, %d nodes; %s" % (row[0], row[1], "; ".join(texts)))
    slopes = {name: round(float(np.nanmedian(q[:, 3])), 3) for name, q in zip(PARAMETERS.values(), mean)}
    step.number("median slope over the depths, pattern in %s" % _title(case), slopes)


def write_recovery(step, results):
    with open(step.path("recovery.csv"), "w") as fh:
        fh.write("case,parameter,depth_km,nodes_with_data,correlation,slope,rms_error_percent,slope_min,slope_max\n")
        for case, runs in results.items():
            slopes = runs[:, :, :, 3]
            tables = np.dstack([runs.mean(axis=0), slopes.min(axis=0), slopes.max(axis=0)])
            for parameter, table in zip(PARAMETERS, tables):
                for row in table:
                    fh.write("%s,%s,%.4f,%d,%.3f,%.3f,%.3f,%.3f,%.3f\n" % (case, parameter, *row))
