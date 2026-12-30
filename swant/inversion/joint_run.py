"""Joint inversion of Rayleigh and Love waves for Vsv and Vsh / Vsv (swant joint), after swant inv of each wave.

Started with the configuration of the Rayleigh waves, whose joint.love_config names that of the Love waves.  The
Rayleigh inversion gives the grid, the depth nodes, the starting model (Vsh / Vsv = 1), the smoothing and damping of
Vsv, the Vs bounds and the number of iterations; both give their travel times and, by the residuals they are left
with alone, the weight of each wave (swant.inversion.joint: the two inversions and their formulas).  Phase velocities
only.

Results in OUTPUT/5_joint/data (OUTPUT: that of the Rayleigh waves; the figures in OUTPUT/5_joint/figures):
  vs_model.csv           one isotropic Vs for both waves: lon, lat, depth, Vs, change from the starting model, DWS of
                         each wave (dws_*: the sum of its derivatives at the node; 0: the wave does not see it)
  anisotropic_model.csv  lon, lat, depth, Vsv, Vsh, Vsh / Vsv, the isotropic mean Vs of Voigt
                         sqrt((2 Vsv^2 + Vsh^2) / 3), the anisotropy 200 (Vsh - Vsv) / (Vsh + Vsv) in percent, DWS of
                         each wave; ratio_*: the share of Vsh / Vsv that comes back, and the centre and thickness (km)
                         of the depths it comes from (joint_resolution)
  fit.csv                per wave and period, and for all periods: the relative travel-time residuals (predicted
                         - observed) of each wave inverted alone, of one Vs for both and of Vsv and Vsh / Vsv: rms_*
                         and mean_* in percent, ratio_* the weighted mean square over that of all travel times of
                         the wave alone
The last depth of both models is the fixed half-space.
"""

import glob
import os
from dataclasses import replace

import numpy as np
import yaml

from .. import config, resources
from ..model_netcdf import write_csv_model
from ..step import Step, StepError, _finished, _record, data_dir, need
from ..steps import STEPS
from . import dsurf_input, joint_resolution
from . import project as P
from . import start_model as S
from .joint import INNER, JointInversion, relative_rms
from .run import DIR as INV_DIR
from .run import PROJECT, at_limits, note_without_mode, read_table

FOLDER = STEPS["joint"].folder
WAVES = ("rayleigh", "love")
MODELS = {"alone": "each wave alone", "one_vs": "one Vs", "anisotropic": "Vsv and Vsh/Vsv"}


def inverted(cfg):
    """The data folder of swant inv of this configuration, when it is up to date."""
    try:
        need(cfg, INV_DIR, PROJECT, "residualLast.dat")
    except StepError as exc:
        raise StepError("%s (with -c %s)" % (exc, cfg["_file"])) from None
    return data_dir(cfg, INV_DIR)


def read_projects(rayleigh, love):
    """The travel times of both waves on the grid, depth nodes and starting model of the Rayleigh inversion ->
    (projects, lowest Vs of the half-space for the Love waves).  A Love wave exists only while it is slower than the
    half-space (start_model.love_half_space), which is raised to that where needed."""
    first = dsurf_input.read_project(os.path.join(rayleigh, PROJECT))
    c = first.control
    folder = os.path.join(love, PROJECT)
    grid = {k: getattr(c, k) for k in ("nx", "ny", "nz", "goxd", "gozd", "dvxd", "dvzd")}
    control = replace(dsurf_input.read_control(os.path.join(folder, "DSurfTomo.in")), **grid)
    times = dsurf_input.read_measurements(os.path.join(folder, control.datafile), control)
    curve = read_table(os.path.join(love, "start_fit.csv"), ("velocity",))
    v = curve["v_average_kms"]
    lowest = S.love_half_space(v * curve["period_s"], v, np.zeros(len(v), bool), first.depths[-1])
    first.vs[-1] = np.maximum(first.vs[-1], np.float32(lowest))
    return (first, dsurf_input.Project(control, times, first.depths, first.vs)), lowest


def check_stations(pdir, control):
    """The Love-wave stations lie on the inverted nodes of the common grid."""
    from ..plotting.inv_figures import surfdata_stations

    lon, lat = nodes(control)
    s = np.array([(q["lon"], q["lat"]) for q in surfdata_stations(pdir).values()])
    if (s.min(axis=0) < (lon[0], lat[-1])).any() or (s.max(axis=0) > (lon[-1], lat[0])).any():
        raise StepError(
            "the stations of the Love waves reach beyond the grid of the Rayleigh-wave inversion: swant joint needs two"
            " runs of the same array"
        )


def open_runs(cfg, love):
    """The finished inversions of the two waves -> (their data folders, projects and lowest Vs of read_projects, the
    residuals each is left with alone (alone) and their weighted rms sigma)."""
    data = [inverted(c) for c in (cfg, love)]
    projects, lowest = read_projects(*data)
    check_stations(os.path.join(data[1], PROJECT), projects[0].control)
    separate = [alone(d) for d in data]
    return data, projects, lowest, separate, [weighted_rms(*a) for a in separate]


def outdated(cfg, love, folder=FOLDER):
    """Why the results of swant joint, or of its checkerboard in folder, do not belong to the present inversions of the
    two waves and settings of joint; [] when they do, or without any."""
    rec = _record(cfg, folder)
    if not rec:
        return []
    out = [] if rec["status"] == "finished" else ["the last `swant joint` did not finish"]
    used = rec["upstream"]
    for wave, c, times in (("Rayleigh", cfg, used), ("Love", love, used["love"])):
        if times[INV_DIR] != _finished(c, INV_DIR):
            out.append("`swant inv` of the %s waves ran after it" % wave)
    changed = ["joint." + k for k in ("gamma_weight", "gamma_damping") if rec["joint"][k] != cfg["joint"][k]]
    return out + (["%s changed" % ", ".join(changed)] if changed else [])


def outdated_note(cfg, love):
    if not (why := outdated(cfg, love)):
        return ""
    return "NOTE: the results in %s are out of date (%s): run `swant joint` again" % (FOLDER, "; ".join(why))


def other_start(cfg, love):
    """A warning when the Love waves were given depth nodes or a starting model (docs/manual/6_inversion.md) and these
    are not those of the present inversion of the Rayleigh waves; "" otherwise."""
    given = [k for k in ("depths_km", "start_model_file") if love["inv"][k]]
    if not given:
        return ""
    projects = [dsurf_input.read_project(os.path.join(data_dir(c, INV_DIR), PROJECT)) for c in (cfg, love)]
    (z, vs), (z_love, vs_love) = [(p.depths, p.vs[:, 0, 0]) for p in projects]
    other = dict(
        depths_km=not np.array_equal(z, z_love),
        start_model_file=not np.allclose(np.interp(z_love, z, vs), vs_love, rtol=0, atol=2e-5),  # MOD has 5 decimals
    )
    other = ["inv." + k for k in given if other[k]]
    if not other:
        return ""
    return (
        "WARNING: the Love waves were inverted with %s other than that of the present inversion of the Rayleigh waves."
        " swant joint takes the depth nodes and the starting model of the Rayleigh waves for both, but the weight of the"
        " Love waves comes from their own inversion: give them the present %s and run their `swant inv` again"
        % (" and ".join(other), os.path.join(cfg["output_dir"], INV_DIR, "data", "start_model.csv"))
    )


def notes_after(cfg):
    """At the end of swant inv of one wave: what rests on its earlier inversion.  The configuration of the Rayleigh waves
    names that of the Love waves; for the Love waves the joint results are looked for in the neighbouring output folders
    (as swant.records.neighbour_indexes), by the configuration file they were made with."""
    after = sorted(s.folder for s in STEPS.values() if s.after == "inv")
    old = [f for f in sorted(os.listdir(cfg["output_dir"])) if any(f == s or f.startswith(s + "_") for s in after)]
    if old:
        yield "NOTE: the results in %s are of an earlier inversion: run their commands again" % ", ".join(old)
    if cfg["data"]["wave"] == "love":
        parent = glob.escape(os.path.dirname(os.path.abspath(cfg["output_dir"])))
        for path in sorted(glob.glob(os.path.join(parent, "*", FOLDER, "params.yaml"))):
            with open(path) as fh:
                used = yaml.safe_load(fh)["joint"]["love_config"]
            if os.path.realpath(used) == os.path.realpath(cfg["_file"]):
                yield (
                    "NOTE: the results in %s are of an earlier inversion of these Love waves: run `swant joint` again"
                    " (with the configuration of the Rayleigh waves)" % os.path.dirname(path)
                )
        return
    love = cfg["joint"]["love_config"]
    if love and os.path.exists(love):
        love = config.load(love)
        if _record(love, INV_DIR).get("status") == "finished" and (note := other_start(cfg, love)):
            yield note


def nodes(c):
    """Longitudes and latitudes (north to south) of the inverted nodes."""
    return float(c.gozd) + np.arange(c.ny - 2) * float(c.dvzd), float(c.goxd) - np.arange(c.nx - 2) * float(c.dvxd)


def alone(data):
    """(times, observed times, Huber weights) of the final model of swant inv."""
    r = np.loadtxt(os.path.join(data, PROJECT, "residualLast.dat"), ndmin=2)
    return r[:, 1], r[:, 2], r[:, 5]


def weighted_rms(times, observed, weights):
    r = weights * (observed - times) / observed
    return float(np.sqrt(r @ r / (weights @ weights)))


def run(cfg):
    from .. import config as C

    love = C.check_joint(cfg)
    data, projects, lowest, separate, sigma = open_runs(cfg, love)
    with Step(cfg, FOLDER, ["data", "inv", "joint", "cores"], love) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        if note := other_start(cfg, love):
            step.say(note)
        c = projects[0].control
        for p in projects:
            t = p.control.periods_rc
            step.say(
                "%s waves: %d travel times, %d periods %.4g-%.4g s"
                % (p.control.wave.title(), len(p.measurements.observed), len(t), t[0], t[-1])
            )
        shallow = []
        for wave, d in zip(WAVES, data):
            lam_min, bounds, (lo_div, hi_div) = shallowest_depth(d, wave)
            shallow.append(bounds)
            step.say(
                "%s waves: shortest wavelength %.3g km; shallowest depth constrained by the data ~%.3g-%.3g km"
                " (lambda/%d to lambda/%d)" % (wave.title(), lam_min, bounds[0], bounds[1], lo_div, hi_div)
            )
            step.number("shallowest depth constrained by %s waves (km)" % wave.title(), [round(b, 2) for b in bounds])
        limit = (max(b[0] for b in shallow), max(b[1] for b in shallow))
        step.say("  Vsh/Vsv shallower than ~%.3g-%.3g km is not constrained by both waves: do not interpret it" % limit)
        step.number("shallowest depth constrained by both waves (km)", [round(b, 2) for b in limit])
        step.say(
            "grid, depth nodes, starting model, Vs smoothing and iterations: those of the Rayleigh-wave inversion"
            " (%d x %d nodes, %d depths)" % (c.nx, c.ny, c.nz)
        )
        half = float(projects[0].vs[-1, 0, 0])
        step.derive(
            "Vs of the half-space (km/s)",
            round(half, 4),
            "that of the starting model, at least %.4g for the Love waves to exist" % lowest,
        )
        for wave, s in zip(WAVES, sigma):
            step.derive(
                "sigma, %s (%%)" % wave,
                float("%.4g" % (100 * s)),
                "weighted rms relative residual of this wave inverted alone: its weight in the joint inversion is"
                " 1 / sigma^2",
            )
        j = JointInversion(projects, sigma, n_cores, P.vp_vs(cfg), step.say)
        fits, models = {"alone": separate}, {}
        step.say("one Vs for both waves")
        vs, state, n = j.one_vs()
        step.number("iterations, one Vs", n)
        step.number("end of the iterations, one Vs", j.end)
        fits["one_vs"], models["one_vs"] = _fit(state, j.observed), (vs, np.ones_like(vs), dws(state))
        step.say("Vsv and Vsh / Vsv, from that model")
        vsv, gamma, state, n = j.release(vs, *gamma_terms(cfg))
        step.number("iterations, Vsv and Vsh/Vsv", n)
        step.number("end of the iterations, Vsv and Vsh/Vsv", j.end)
        if n == 0:
            step.say("  WARNING: no update was made, Vsh/Vsv = 1 is the starting value and not a result")
        fits["anisotropic"], models["anisotropic"] = _fit(state, j.observed), (vsv, gamma, dws(state))
        note_without_mode(step, state[1].without_mode)
        step.say("the depths Vsh / Vsv comes from")
        kernels = joint_resolution.of_model(j, state, vsv, gamma, j.smooth_gamma(*gamma_terms(cfg)))
        say_kernels(step, projects, kernels, np.minimum(*models["anisotropic"][2]) > 0)
        write_models(step, projects[0], models, kernels)
        table = fit_table(projects, fits, sigma)
        write_fit(step, table)
        for wave in WAVES:
            total = next(r for r in table if r["wave"] == wave and r["period_s"] == "all")
            step.number(
                "relative residual, %s waves (rms, %%)" % wave.title(),
                {name: round(total["rms_" + m], 3) for m, name in MODELS.items()},
            )
        for name, m in (("Vsv (km/s)", vsv), ("Vsh/Vsv", gamma)):
            step.number("%s range" % name, [round(float(q), 3) for q in (m[INNER].min(), m[INNER].max())])
        for name, m in (("Vsv", vsv), ("Vsh", vsv * gamma)):
            _, at = at_limits(os.path.join(data[0], PROJECT), m[INNER])
            step.number("inverted nodes at the %s limits (lower, upper)" % name, at)
            if any(at):
                step.say(
                    "  note: %d of %d inverted nodes at the lower %s limit %g km/s, %d at the upper %g km/s: the model is"
                    " clipped there (inv.vs_min_kms, inv.vs_max_kms)"
                    % (at[0], m[INNER].size, name, c.minvel, at[1], c.maxvel)
                )
        step.draw()


def shallowest_depth(data, wave):
    """Shortest phase wavelength (km) and the shallowest depth range (lo, hi) constrained by the data, using the
    formula of swant inv (run.py): lambda/3 to lambda/2 for Rayleigh waves, lambda/6 to lambda/4 for Love waves."""
    curve = read_table(os.path.join(data, "start_fit.csv"), ("velocity",))
    phase = curve[curve["velocity"] == "phase"]
    lam_min = float((phase["period_s"] * phase["v_average_kms"]).min())
    lo, hi = (3, 2) if wave == "rayleigh" else (6, 4)
    return lam_min, (lam_min / lo, lam_min / hi), (lo, hi)


def gamma_terms(cfg):
    """The smoothing and damping weights of gamma."""
    return [float(cfg["joint"][k]) for k in ("gamma_weight", "gamma_damping")]


def say_kernels(step, projects, kernels, seen):
    """Medians of joint_resolution.of_model over the nodes both waves see, by depth, and what limits the depth."""
    depths = projects[0].depths[:-1]
    shape = (len(depths), -1)
    kernels, seen = kernels.reshape(*shape, 3), seen.reshape(shape)
    centre = np.nan
    for z, k, s in zip(depths, kernels, seen):
        if s.any():
            share, centre, thickness = np.nanmedian(k[s], axis=0)
            step.say(
                "  Vsh/Vsv at %.3g km: %.2f of it comes back, from depths centred at %.3g km, %.3g km thick (medians)"
                % (z, share, centre, thickness)
            )
    periods, love = projects[1].control.periods_rc, projects[1].measurements
    last = love.row_periods() == len(periods)
    wavelength = periods[-1] * np.median(love.distance[last] / love.observed[last])
    step.number("Vsh/Vsv comes from depths down to (km)", float("%.3g" % centre))
    step.number("longest wavelength of the Love waves (km)", float("%.3g" % wavelength))


def _fit(state, observed):
    return [(s.times, o.astype(float), s.weights) for s, o in zip(state, observed)]


def dws(state):
    """Derivative weight sum of each wave with respect to Vsv at the inverted nodes, as swant inv's."""
    return [np.asarray(abs(s.matrices[0]).sum(axis=0)).ravel() for s in state]


def write_models(step, project, models, kernels):
    lon, lat = nodes(project.control)
    z, y, x = (q.ravel() for q in np.meshgrid(project.depths, lon, lat, indexing="ij"))
    whole = (slice(None), slice(1, -1), slice(1, -1))  # with the half-space
    pad = lambda d: np.r_[d, np.zeros(z.size - d.size)]
    vs, _, seen = models["one_vs"]
    v, start = vs[whole].ravel(), project.vs[whole].ravel()
    columns = [y, x, z, v, 100 * (v / start - 1), *map(pad, seen)]
    header = "lon,lat,depth_km,vs_kms,dvs_percent,dws_rayleigh,dws_love"
    formats = ["%.6f", "%.6f", "%.4f", "%.5f", "%.3f", "%.6g", "%.6g"]
    np.savetxt(step.path("vs_model.csv"), np.c_[tuple(columns)], formats, ",", header=header, comments="")
    vsv, gamma, seen = models["anisotropic"]
    v, g = (q[whole].ravel().astype(float) for q in (vsv, gamma))
    columns = [y, x, z, v, v * g, g, v * np.sqrt((2 + g**2) / 3), 200 * (g - 1) / (g + 1), *map(pad, seen)]
    columns += [np.r_[k, np.full(z.size - k.size, np.nan)] for k in kernels.T]
    header = (
        "lon,lat,depth_km,vsv_kms,vsh_kms,vsh_vsv,vs_voigt_kms,anisotropy_percent,dws_rayleigh,dws_love,ratio_share,"
        "ratio_depth_centre_km,ratio_depth_thickness_km"
    )
    formats = ["%.6f", "%.6f", "%.4f", "%.5f", "%.5f", "%.5f", "%.5f", "%.3f", "%.6g", "%.6g", "%.3f", "%.4f", "%.4f"]
    np.savetxt(step.path("anisotropic_model.csv"), np.c_[tuple(columns)], formats, ",", header=header, comments="")
    for name in ("vs_model.csv", "anisotropic_model.csv"):
        write_csv_model(step.path(name), "rayleigh,love")


def fit_table(projects, fits, sigma):
    """Rows of fit.csv: a dict per wave and period, and period "all" (module text)."""
    out = []
    for i, p in enumerate(projects):
        per = p.measurements.row_periods()
        for k, t in [(0, "all"), *enumerate(p.control.periods_rc, start=1)]:
            m = (per == k) | (k == 0)
            row = dict(wave=WAVES[i], period_s=t, travel_times=int(m.sum()))
            for name, waves in fits.items():
                times, observed, w = (q[m] for q in waves[i])
                row["rms_" + name] = 100 * relative_rms(times, observed)
                row["mean_" + name] = 100 * float(np.mean(times / observed - 1))
                row["ratio_" + name] = (weighted_rms(times, observed, w) / sigma[i]) ** 2
            out.append(row)
    return out


def write_fit(step, table):
    numbers = ["%s_%s" % (q, m) for q in ("rms", "mean", "ratio") for m in MODELS]
    with open(step.path("fit.csv"), "w") as fh:
        fh.write(",".join(["wave", "period_s", "travel_times", *numbers]) + "\n")
        for r in table:
            t = r["period_s"] if r["period_s"] == "all" else "%.6f" % r["period_s"]
            fh.write(",".join([r["wave"], t, "%d" % r["travel_times"], *("%.4f" % r[k] for k in numbers)]) + "\n")
