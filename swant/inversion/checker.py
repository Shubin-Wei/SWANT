"""Resolution test (swant checker): the checkerboard test (Leveque et al. 1993) on the paths and periods of the
inversion.

The true model is the starting model of swant inv times 1 + a sin(pi x / s) sin(pi y / s) (a = checker.amplitude,
s = the cell size given with --size, at least twice the grid spacing; a line array: 1 + a sin(pi (u / s - shift)),
u along the line, shift in cell widths) at the nodes the inversion updates (the outer boundary and the half-space
stay).  With --flip-depth the sign of the pattern changes at that depth, or at each of several, to see how anomalies of
different depths are separated; along a line it does so by default, at depths that follow from the depth nodes
(alternating_depths), as the section shows cells in distance and depth.  Travel times of the true model are computed
for every pair and period of the inversion (DSurfTomo's synthetic mode), Gaussian noise is added, and the data are
inverted with the same settings as the real data.  Noise: checker.noise auto takes, per period, the robust standard deviation (1.4826 MAD) of the residuals the 3-D model
leaves (so the synthetic data are about as noisy as the real data, Rawlinson & Spakman 2016); a number is used as
the standard deviation in seconds for every period.  For a line array, four phases along the line (0 and 1/2 cell
shift, both signs; Zelt 1998; Rawlinson & Spakman 2016) are inverted so the summary does not depend on where a
single pattern falls against the stations and noise realization; recovery.csv holds the four-phase mean, the log
reports the mean and range per depth, and model.csv and figures/checker.png show the unshifted pattern.

With --waves the phase travel times of the true model are those of waves (waves.py), whatever the inversion uses: with
rays in both, cells about a wavelength wide seem better recovered than those of the ground.

With --recover, --only or --without in the place of --size the true model is that of swant inv: recovery_test.

Results in OUTPUT/5_checker_<size>km[_flip<depths>km][_waves]/data (the figures in its figures/):
  model.csv      lon, lat, depth, true and recovered dVs (% of the starting model), DWS (0: no data), at the nodes
                 of the inversion (for a line array, the unshifted pattern)
  recovery.csv   per depth: nodes with data (DWS > 0), correlation and regression slope of recovered on true
                 perturbation; for a line array only nodes within half a grid spacing of a station are counted, and
                 the correlation and slope are the mean over the four shifted/reversed phases.  The slope is the
                 fraction of the anomaly the inversion recovers at that size.
"""

import os
import shutil
from typing import NamedTuple

import numpy as np

from .. import resources
from ..step import Step, data_dir, need
from . import dsurf_input
from . import project as P
from .run import DIR as INV_DIR
from .run import PROJECT, residual_table

LINE_SHIFTS = (0.0, 0.5, 1.0, 1.5)  # 0 and 1/2 cell shift, both signs (Zelt 1998; Rawlinson & Spakman 2016)


def folder(size, flip, name="5_checker", waves=False):
    """flip: the depth or depths of --flip-depth, in the name joined by "-"; None: not given."""
    flipped = "" if flip is None else "_flip%skm" % "-".join("%g" % d for d in np.atleast_1d(flip))
    return "%s_%gkm%s%s" % (name, size, flipped, "_waves" * waves)


def alternating_depths(z):
    """The depths at which the pattern along a line changes sign, from the depth nodes z (the last one, the half-space,
    is fixed): layers of cells of two nodes at least, one would be mostly smoothing, and from the second on with a
    bottom three times as deep as the top or more, which makes them as thick as the depth of their middle.  A surface
    wave senses the ground to a depth proportional to its wavelength, so the thickness it can tell apart grows in
    proportion to the depth (e.g. Foti et al. 2018)."""
    inverted = np.round(np.asarray(z, float), 4)[:-1]  # they are stored in single precision
    flips, first = [], 0  # first: the top node of the present layer
    while True:
        deep = np.flatnonzero(inverted >= 3 * inverted[first] - 1e-6)
        after = max(first + 2, deep[0] if deep.size else len(inverted))
        if after > len(inverted) - 2:
            return flips
        flips.append(float(inverted[after]))
        first = after


def flip_depths(step, z, flip):
    """The depths at which the sign changes: those given (flip: a number, several, or None), else for a line array
    alternating_depths of the nodes z."""
    if flip is None and step.cfg["data"]["array"] == "line":
        rule = "layers of cells of two depth nodes or more, their bottom three times as deep as their top; --flip-depth sets others"
        return step.derive("flip_depths_km", alternating_depths(z), rule)
    return [] if flip is None else sorted({float(d) for d in np.atleast_1d(flip)})


def noise_sd(cfg, src):
    """Rows of residual_table and the standard deviation (s) of the noise added to the travel times of each (0 for a
    period without a residual)."""
    rows, _, _ = residual_table(src)
    v = cfg["checker"]["noise"]
    return rows, np.nan_to_num(rows[:, 8]) if v == "auto" else np.full(len(rows), float(v))


def noise_file(cfg, src, dst):
    """noise_seconds.txt: period, kind (0 phase, 1 group) and standard deviation (s) of the noise added to the
    travel times of each period block."""
    rows, sd = noise_sd(cfg, src)
    np.savetxt(
        os.path.join(dst, "noise_seconds.txt"),
        np.c_[rows[:, 0], rows[:, 1], sd],
        fmt="%.6f %d %.6g",
        header="period_s kind noise_sd_s",
    )
    return sd


class Synthetic(NamedTuple):
    """The DSurfTomo project of a synthetic test: the paths, periods, starting model and settings of swant inv."""

    folder: str
    cores: int
    project: dsurf_input.Project  # of swant inv
    grid: dict
    depths: np.ndarray
    start: np.ndarray  # Vs of the starting model at the depths
    stations: dict
    line: tuple | None  # of a line array (maps.section_lines)

    @property
    def near(self):
        """The arguments of counted and recovery: those of a line array count only the nodes near a station."""
        return dict(stations=self.stations if self.line else None, grid=self.grid)


def prepare(step, cfg, src):
    """The Synthetic project of the inversion in src, in the results of the step."""
    n_cores, how = resources.cores(cfg["cores"])
    step.say("cores: %d (%s)" % (n_cores, how))
    pdir = step.path(PROJECT)
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
    os.makedirs(pdir)
    P.copy_data(src, pdir)
    pr = dsurf_input.read_project(src)
    c = pr.control
    g = dict(nx=c.nx, ny=c.ny, goxd=float(c.goxd), gozd=float(c.gozd), dvxd=float(c.dvxd), dvzd=float(c.dvzd))
    from ..plotting.inv_figures import surfdata_stations
    from ..plotting.maps import section_lines

    stations = surfdata_stations(src)
    line = section_lines(stations, line=True)[0] if cfg["data"]["array"] == "line" else None
    inv = dict(
        cfg["inv"],
        vs_min=float(c.minvel),
        vs_max=float(c.maxvel),
        weight=float(c.weight),
        damping=float(c.damp),
        iterations=c.maxiter,
        outlier_mad=float(c.threshold),
        travel_times=c.travel_times,
    )
    P.write_control(
        os.path.join(pdir, "DSurfTomo.in"),
        g,
        c.nz,
        c.nsrc,
        inv,
        dict(phase=list(c.periods_rc), group=list(c.periods_rg)),
        synthetic=1,
        wave=c.wave,
    )
    z, start = np.asarray(pr.depths, float), np.asarray(pr.vs[:, 0, 0], float)
    return Synthetic(pdir, n_cores, pr, g, z, start, stations, line)


def noise_text(cfg, sd):
    return "noise per period %.3g-%.3g ms (checker.noise = %s)" % (
        1e3 * np.nanmin(sd),
        1e3 * np.nanmax(sd),
        cfg["checker"]["noise"],
    )


def invert(step, cfg, test, waves):
    """Travel times of the true model MOD.true with noise, and their inversion -> model_rows."""
    from . import dsurf_main
    from .run import Progress

    dsurf_main.run(
        test.folder,
        "DSurfTomo.in",
        test.cores,
        dws_file="dws.txt",
        screen=Progress(step.say),
        write_iterations=False,
        vp_vs=P.vp_vs(cfg),
        true_waves=waves,
    )
    return model_rows(test.folder, test.depths, test.start)


def write_rows(step, m):
    np.savetxt(
        step.path("model.csv"),
        m,
        fmt=("%.6f", "%.6f", "%.4f", "%.3f", "%.3f", "%.6g"),
        delimiter=",",
        header="lon,lat,depth_km,true_dvs_percent,dvs_percent,dws",
        comments="",
    )


def write_recovery(step, rec):
    np.savetxt(
        step.path("recovery.csv"),
        rec,
        fmt=("%.4f", "%d", "%.3f", "%.3f"),
        delimiter=",",
        header="depth_km,nodes_with_data,correlation,slope",
        comments="",
    )


def run(cfg, size=None, flip_depth=None, joint=False, waves=False, recover=False, only=None, without=None):
    """joint: the test of swant joint (joint_checker); waves: phase travel times of waves through the true model;
    recover, only, without: the model of swant inv in the place of a checkerboard (recovery_test)."""
    from .. import config as C
    from . import joint_checker, recovery_test

    if sum((size is not None, recover, only is not None, without is not None)) != 1:
        raise C.ConfigError("swant checker: give one of --size, --recover, --only and --without")
    if size is None:
        if joint or flip_depth is not None:
            raise C.ConfigError("swant checker: --joint and --flip-depth go with --size only")
        recovery_test.run(cfg, only, without, waves)
        return
    if joint and waves:
        raise C.ConfigError("swant checker: --joint has no --waves")
    if joint:
        joint_checker.run(cfg, size, flip_depth)
        return
    C.check_checker(cfg, size, flip_depth, waves)
    src = data_dir(cfg, INV_DIR, PROJECT)
    need(cfg, INV_DIR, PROJECT, "DSurfTomo.inMeasure.dat")
    # before the step, which would remove the figures of its last run
    check_size(size, dsurf_input.read_control(os.path.join(src, "DSurfTomo.in")).dvxd)
    with Step(cfg, folder(size, flip_depth, waves=waves), ["data", "inv", "checker", "cores"]) as step:
        test = prepare(step, cfg, src)
        z, is_line = test.depths, test.line is not None
        amp = float(cfg["checker"]["amplitude"])
        flips = flip_depths(step, z, flip_depth)
        sd = noise_file(cfg, src, test.folder)
        step.say("checkerboard: cells %g km, +-%g %%%s; %s" % (size, 100 * amp, flip_text(flips), noise_text(cfg, sd)))
        shifts = LINE_SHIFTS if is_line else (0.0,)
        recs = []
        for idx, shift in enumerate(shifts):
            pattern, sign = true_pattern(test.grid, z, float(size), amp, test.line, flips, shift)
            true = os.path.join(test.folder, "MOD.true")
            P.write_model(true, z, test.start, test.grid, header=False, pattern=pattern, depth_sign=sign)
            if is_line:
                step.say("phase %d/%d (shift %g cell)" % (idx + 1, len(shifts), shift))
            m = invert(step, cfg, test, waves)
            recs.append(recovery(m, **test.near))
            if idx == 0:
                write_rows(step, m)
        if is_line:
            rec, r_rng, sl_rng = average_recovery(recs)
            step.say(
                "recovery: counting nodes with data within half a horizontal grid spacing of a station "
                "(mean and range over 4 pattern phases: 0, 1/2 cell, both signs)"
            )
        else:
            rec = recs[0]
        write_recovery(step, rec)
        if is_line:
            for i, row in enumerate(rec):
                step.say(
                    "  depth %.3f km: %d nodes with data, correlation %.2f (%.2f to %.2f), slope %.2f (%.2f to %.2f)"
                    % (row[0], row[1], row[2], r_rng[i, 0], r_rng[i, 1], row[3], sl_rng[i, 0], sl_rng[i, 1])
                )
        else:
            say_recovery(step, rec)
        step.number("median slope over the depths", round(float(np.nanmedian(rec[:, 3])), 3))
        own = waves or test.project.control.travel_times == "waves"
        step.say(
            "NOTE: the checkerboard shows how the paths and the regularization resolve a pattern of this size; wrong "
            "cycle counts and higher modes do not show in it%s (docs/gallery/checkerboard.md)"
            % ("" if own else ", nor that cells about a wavelength wide are weaker for waves than for rays: --waves")
        )
        shutil.rmtree(test.folder)
        step.draw()


def say_recovery(step, rec):
    for row in rec:
        step.say("  depth %.3f km: %d nodes with data, correlation %.2f, slope %.2f" % tuple(row))


def check_size(size, dvxd):
    from ..config import ConfigError

    spacing = float(dvxd) * P.KM_PER_DEG  # dvxd: the spacing in degrees to 3 digits (project.grid)
    if size < 0.99 * 2 * spacing:  # at the nodes x = n h, sin(pi x / s) is 0 for s = h, aliased for s < 2h
        raise ConfigError(
            "swant checker --size %g km: at least twice the grid spacing of swant inv (%.3g km)" % (size, spacing)
        )


def flip_text(flips):
    return ", sign reversed at %s km" % ", ".join("%g" % d for d in flips) if flips else ""


def true_pattern(g, z, size, amp, line=None, flips=(), shift=0.0):
    """The checkerboard [ny, nx] (project.checker_pattern) and its sign at each depth z, reversed from each depth of
    flips down: zero at the nodes the inversion keeps fixed, the outer boundary and the half-space (their perturbation
    cannot be recovered)."""
    check_size(size, g["dvxd"])
    pattern = P.checker_pattern(g, size, amp, line, shift=shift)
    pattern[[0, -1], :] = pattern[:, [0, -1]] = 0.0
    depth = np.round(np.asarray(z, float), 4)  # as in alternating_depths
    sign = (-1.0) ** np.searchsorted(np.asarray(flips, float), depth, side="right")
    sign[-1] = 0.0
    return pattern, sign


def average_recovery(recs):
    """The recovery() tables of the pattern phases -> their mean, and per depth the [min, max] over the phases of
    the correlation and of the slope.  A depth without data is NaN in every phase (the paths are the same)."""
    stack = np.asarray(recs, float)
    mean = stack[0].copy()
    mean[:, 2:] = stack[:, :, 2:].mean(axis=0)
    lo, hi = stack[:, :, 2:].min(axis=0), stack[:, :, 2:].max(axis=0)
    return mean, np.c_[lo[:, 0], hi[:, 0]], np.c_[lo[:, 1], hi[:, 1]]


def model_rows(pdir, z, vs1d):
    """lon, lat, depth, true and recovered dVs (% of the starting model z, vs1d) and DWS of the inverted nodes."""
    true = np.loadtxt(os.path.join(pdir, "Vs_model.real"), ndmin=2)
    syn = np.loadtxt(os.path.join(pdir, "DSurfTomo.inSyn.dat"), ndmin=2)
    dws = np.loadtxt(os.path.join(pdir, "dws.txt"), ndmin=2)[:, 3]
    b = np.interp(syn[:, 2], z, vs1d)
    return np.c_[syn[:, :3], 100 * (true[:, 3] / b - 1), 100 * (syn[:, 3] / b - 1), dws]


def near_stations(xy, stations, grid):
    """Nodes within half a horizontal grid spacing of a station."""
    from scipy.spatial import cKDTree

    coords = np.array([(s["lon"], s["lat"]) for s in stations.values()])
    lat0 = 0.5 * (coords[:, 1].min() + coords[:, 1].max())
    scale = P.KM_PER_DEG * np.array([np.cos(np.radians(lat0)), 1.0])
    # Local spherical coordinates and the half-spacing criterion of the example inversion score.
    origin = coords[0]
    distance, _ = cKDTree((coords - origin) * scale).query((xy - origin) * scale)
    spacing = min(grid["dvzd"] * scale[0], grid["dvxd"] * scale[1])
    return distance <= 0.5 * spacing


def counted(m, stations=None, grid=None):
    """The nodes of model_rows m the statistics count: those with data (DWS > 0), and for a line array (its stations and
    inversion grid given) within half a horizontal node spacing of a station."""
    covered = m[:, 5] > 0
    if stations is not None:
        covered &= near_stations(m[:, :2], stations, grid)
    return covered


def recovery(m, stations=None, grid=None):
    """Per depth of model_rows m: nodes counted (counted), correlation and slope of recovered on true dVs."""
    covered = counted(m, stations, grid)
    rows = []
    for zk in np.unique(np.round(m[:, 2], 4)):
        k = (np.abs(m[:, 2] - zk) < 1e-4) & covered
        x, y = m[k, 3], m[k, 4]
        if k.sum() < 3 or np.ptp(x) == 0:
            rows.append((zk, int(k.sum()), np.nan, np.nan))
            continue
        rows.append((zk, int(k.sum()), float(np.corrcoef(x, y)[0, 1]), float(np.dot(x, y) / np.dot(x, x))))
    return np.array(rows)
