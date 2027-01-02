"""Step 4 (swant inv): 1-D starting model and 3-D direct inversion of the travel times.

  0. data (data.wave: Rayleigh waves, or Love waves for Vsh): inv.data = phase (the phase travel times), group (the group travel times) or both; within inv.band_hz;
  1. average curves: the geometric mean velocity of all pairs at each inversion period, by least squares also where a
     pair has no value (start_model.same_pairs), so that no step comes from other pairs at other periods.  The inversion periods: the measured frequencies on every
     fifth point of the 1-2-5 measurement grid, project.INV_EVERY; a period needs max(5, min(50, a quarter of the
     pairs)) pairs by default (inv.min_pairs), in the average curves and in the 3-D inversion);
  2. depth nodes (inv.depths_km, or the rule of start_model.depth_nodes) and the 1-D starting model (inv.
     start_model_file, or the 1-D inversion of the average curves, start_model.invert1d); wavelengths are taken
     from the phase velocities, or from the group velocities when only these are used (velocity x period); with inv.qs the
     dispersion that attenuation causes is taken out of the curves and of every travel time (attenuation);
  3. grid: inv.grid_km, or the median wavelength of all measured values / 3 rounded down to 1, 1.5, 2, 3, 4, 5,
     7.5 x 10^k (lateral resolution of surface-wave tomography is about a wavelength; at least three nodes sample it);
  4. the 3-D inversion (Fang et al. 2015, DSurfTomo's method in Python, swant.inversion.dsurf_main): every iteration
     traces the rays in the current model (fast marching; inv.travel_times: waves goes on with the phase travel times
     of waves, swant.inversion.waves), computes the depth kernels, gives Huber weights to the relative
     travel-time residuals further than inv.outlier_mad x 1.4826 MAD from the median of their period (phase and
     group apart), and solves for the update with smoothing (inv.weight) and damping (inv.damping) of the relative
     perturbation of the model itself (swant.inversion.model_regularization).

Results in OUTPUT/4_inv/data (the figures in OUTPUT/4_inv/figures):
  dsurftomo/          the DSurfTomo project (surfdata.dat, DSurfTomo.in, MOD) and its final outputs (log,
                      residuals, final model, DWS); the same files run with the original DSurfTomo once
                      weight, damp and threshold of DSurfTomo.in are set on its scale (they hold SWANT's)
  start_model.csv     depth, Vs of the starting model
  start_fit.csv       period, velocity, pairs, average velocity (1.), and starting-model prediction
  vs_model.csv        lon, lat, depth, Vs, dVs (% of the starting model), DWS (data sensitivity; 0: no data); the
                      last depth is the fixed half-space (data.wave: love: the velocity in every file is Vsh)
  residuals.csv       per period and velocity: travel times, kept, rms (start/final, of the travel times kept for
                      both), variance reduction, relative rms
"""

import os
import shutil
from functools import partial
from itertools import islice

import numpy as np

from .. import resources
from ..config import VS_LIMIT
from ..disp_pairs import sides_differ_at
from ..geo import ROUND, nearest_neighbour_km, nice_number, round_step
from ..model_netcdf import write_csv_model
from ..periods import by_period, told, told_band
from ..signal import grid_freqs
from ..step import Step, need
from . import attenuation
from . import project as P
from . import start_model as S

DIR = "4_inv"
PROJECT = "dsurftomo"
READ_ROWS = 100_000  # rows of a table read at a time: millions of them as text take several times the numbers


def read_table(path, text=("sta1", "sta2")):
    """A CSV table of SWANT with a header line -> structured array, at least 1-D: the columns text as text, the
    others as numbers, an empty cell (a rejected c or U, no prediction) NaN.  (dtype=None would read a column without
    any value as False, which passes np.isfinite, and one row as a 0-d array.)"""
    parts = []
    with open(path, encoding="utf-8") as fh:
        dtype = [(n, "U64" if n in text else float) for n in fh.readline().strip().split(",")]
        while lines := list(islice(fh, READ_ROWS)):
            if not any(line.strip() for line in lines):  # numpy would warn
                continue
            try:
                part = np.genfromtxt(lines, delimiter=",", dtype=dtype, encoding="utf-8", ndmin=1)
            except ValueError as error:
                before = 1 + READ_ROWS * len(parts)
                raise ValueError("%s, lines counted from line %d: %s" % (path, before + 1, error)) from None
            # U64 takes 256 bytes a name, most of the table: as wide as the longest of these rows
            width = [(n, "U%d" % max(1, np.strings.str_len(part[n]).max()) if n in text else float) for n, _ in dtype]
            parts.append(part.astype(width))
    return np.concatenate(parts) if parts else np.empty(0, dtype)


def min_pairs(n_pairs):
    return int(max(5, min(50, n_pairs // 4)))


def measurements(step, inv, disp):
    """The accepted velocities within inv.band_hz -> (table, pairs that a period needs)."""
    tab = read_table(disp)
    if inv["band_hz"] is not None:
        lo, hi = (float(f) for f in inv["band_hz"])
        tab = tab[(tab["frequency_hz"] >= lo) & (tab["frequency_hz"] <= hi)]
        step.say("inv.band_hz: the measurements at %s" % told_band(lo, hi, by_period((lo, hi))))
    if tab.size == 0:
        raise RuntimeError("%s has no accepted measurement%s" % (disp, " in inv.band_hz" * bool(inv["band_hz"])))
    least = inv.get("min_pairs")
    if least is not None:
        step.say("pairs per period, at least = %d (inv.min_pairs)" % least)
        return tab, least
    pts = np.column_stack((tab["lat1"], tab["lon1"], tab["lat2"], tab["lon2"]))
    pairs = int(np.unique(np.ascontiguousarray(pts), axis=0).shape[0])
    return tab, step.derive(
        "pairs per period, at least", min_pairs(pairs), "max(5, min(50, pairs / 4)) of %d pairs" % pairs
    )


def inversion_curve(tab, kind, need_pairs):
    """The average curve of one kind of velocity at the periods inverted: rows (period, median velocity, pairs)."""
    full = S.average_curve(np.round(tab["period_s"], 6), tab[P.KINDS[kind][0]], need_pairs)
    external = P.external_periods(tab, kind)
    flag = "external_c" if kind == "phase" else "external_u"
    native = full[:, 0]
    if flag in tab.dtype.names:
        native_periods = np.round(tab["period_s"][(tab[flag] != 1) & np.isfinite(tab[P.KINDS[kind][0]])], 6)
        native = native[np.isin(native, native_periods)]
    periods = {round(float(1.0 / f), 6) for f in P.inversion_freqs(1.0 / native, P.INV_EVERY)}
    periods.update(external)
    return full[[round(float(t), 6) in periods for t in full[:, 0]]]


def average_curve_error(tab, T, d, draws=100):
    """Relative error (rms over the periods) of the average phase curve d: its spread when the stations are drawn again
    with replacement (bootstrap; 50-200 draws are enough for a standard error, Efron & Tibshirani 1993).  Stations, not
    pairs, because the pairs of one station share its errors; a pair counts as often as both of its stations together
    were drawn.  It does not see an error common to all pairs."""
    table, pairs = S.by_pair(np.round(tab["period_s"], 6), tab["c_kms"], np.c_[tab["sta1"], tab["sta2"]], T)
    names, station = np.unique(pairs, return_inverse=True)
    station, has = station.reshape(-1, 2), np.isfinite(table)
    curves = []
    for times in np.random.default_rng(0).multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws):
        weight = (times[station[:, 0]] * times[station[:, 1]]).astype(float)
        if all(weight[has[:, k]].any() for k in range(len(T))):
            curves.append(S.same_pairs(table, weight))
    return float(np.sqrt(np.mean((np.std(curves, axis=0) / d) ** 2)))


def smooth_steps(tab, avgs, need_pairs, say):
    """Replaces the medians in avgs (inversion_curve of each kind) by the curves of start_model.same_pairs, phase and
    group velocities together so that both are of the same ground, and says so."""
    pairs, period = np.column_stack((tab["sta1"], tab["sta2"])), np.round(tab["period_s"], 6)
    table = np.hstack([S.by_pair(period, tab[P.KINDS[kind][0]], pairs, avg[:, 0])[0] for kind, avg in avgs.items()])
    curves = np.split(S.same_pairs(table), np.cumsum([len(avg) for avg in avgs.values()])[:-1])
    for (kind, avg), curve in zip(avgs.items(), curves):
        change = 100 * (curve / avg[:, 1] - 1)
        most = int(np.argmax(np.abs(change)))
        say(
            "average %s velocities: periods with >= %d pairs; the mean of all pairs, by least squares also where a pair "
            "has no value; furthest from the median of the values at %.4g s, %+.1f %%"
            % (kind, need_pairs, avg[most, 0], change[most])
        )
        avg[:, 1] = curve


def too_few(problem, tab, avgs, need_pairs, inv, imported=False):
    """The error of an inversion without enough periods: the problem, the pairs at the frequencies it can take (avgs:
    inversion_curve of each kind) and what to change."""
    text = [
        "%s. The inversion takes only about every %d-th measured frequency: 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k Hz, and the "
        "lowest and the highest with enough pairs when they lie 15 %% or more outside these" % (problem, P.INV_EVERY)
    ]
    if any(P.external_periods(tab, kind).size for kind in avgs):
        text = [
            problem.replace(" of the inversion grid", ""),
            "Explicitly supplied periods are retained when they have enough pairs; native measurements use the inversion grid",
        ]
    for kind, avg in avgs.items():
        f, n = np.unique(tab["frequency_hz"][np.isfinite(tab[P.KINDS[kind][0]])], return_counts=True)
        if not f.size:
            continue
        grid = np.r_[grid_freqs(f[0], f[-1], P.INV_EVERY), 1 / avg[:, 0], 1 / P.external_periods(tab, kind)]
        on = np.isclose(f[:, None], grid, rtol=1e-4).any(axis=1)
        text.append(
            "%s velocity: %d of %d measured frequencies have %d pairs, %d of them are taken; pairs at the frequencies "
            "considered: %s"
            % (
                kind,
                (n >= need_pairs).sum(),
                len(f),
                need_pairs,
                len(avg),
                ", ".join("%s: %d" % (told(a, by_period(f)), b) for a, b in zip(f[on], n[on])) or "none",
            )
        )
    change = ["widen inv.band_hz (now %g-%g Hz)" % tuple(inv["band_hz"])] if inv["band_hz"] else []
    change.append("set inv.min_pairs (now %d pairs per period, minimum 5)" % need_pairs)
    if inv["data"] != "both" and (not imported or all(np.isfinite(tab[col]).any() for col, _ in P.KINDS.values())):
        change.append("use both velocities (inv.data: both)")
    if imported:
        change.append("supply more periods or station pairs of accepted dispersion")
    else:
        change.append(
            "have more velocities accepted by swant disp (3_disp/data/rejections.csv shows what rejects them; its band: "
            "disp.fmin_hz, disp.fmax_hz)"
        )
    return RuntimeError(". ".join(text) + ". To change this: " + "; or ".join(change))


def grid_spacing(step, inv, tab, kind):
    """inv.grid_km (km), or the rule from the wavelengths of one kind of velocity."""
    if inv["grid_km"] is not None:
        return float(inv["grid_km"])
    col = tab[P.KINDS[kind][0]]  # every measured frequency, not only the periods used: independent
    ok = np.isfinite(col)  # of the inversion grid
    lam = float(np.median(col[ok] * tab["period_s"][ok]))
    return step.derive(
        "inv.grid_km",
        nice_number(lam / 3, "down", ROUND),
        "median wavelength of all measured values %.4g km / 3, rounded down to 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k "
        "(at least three nodes per wavelength)" % lam,
    )


def run(cfg):
    from .. import config as C

    C.check_inv(cfg)
    disp = need(cfg, "3_disp", "dispersion.csv")
    if cfg["data"]["array"] == "areal":  # stations on a line have no hull for the maps: say so before the inversion
        from .. import stations
        from ..plotting import maps

        sta = stations.used(cfg)
        maps.hull_ring([s["lon"] for s in sta.values()], [s["lat"] for s in sta.values()])
    with Step(cfg, DIR, ["data", "inv", "cores"]) as step:
        constants(step, cfg["data"]["wave"])
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        pdir, z, vs = prepare(cfg, step, disp)
        solve(pdir, n_cores, step, P.vp_vs(cfg))
        results(pdir, step.data, z, vs, step)
        from . import joint_run

        for note in joint_run.notes_after(cfg):
            step.say(note)
        step.draw()


def prepare(cfg, step, disp):
    """Prepare the travel times, grid and starting model used by the 3-D inversions."""
    from .. import config as C

    inv, wave = dict(cfg["inv"]), cfg["data"]["wave"]
    all_kinds = P.kinds(inv["data"])
    tab, need_pairs = measurements(step, inv, disp)
    avgs, used = {}, {}
    for kind in all_kinds:
        if not np.isfinite(tab[P.KINDS[kind][0]]).any():
            raise RuntimeError("no %s-velocity measurements in %s" % (kind, disp))
        avgs[kind] = inversion_curve(tab, kind, need_pairs)
        if not len(avgs[kind]):
            problem = "no %s-velocity period has %d pairs" % (kind, need_pairs)
            raise too_few(problem, tab, {kind: avgs[kind]}, need_pairs, inv, bool(cfg["dispersion"]["file"]))
        used[kind] = {round(float(t), 6) for t in avgs[kind][:, 0]}
    recs, periods, merged = P.records(tab, inv["data"], used)
    if merged:
        step.say(
            "  stations at the same place: %d velocities averaged with those of another pair between the same "
            "two places (DSurfTomo knows a station by its coordinates)" % merged
        )
    for kind, ps in periods.items():
        if len(ps) < 2:
            problem = "fewer than 2 %s-velocity periods of the inversion grid have %d pairs" % (kind, need_pairs)
            raise too_few(problem, tab, avgs, need_pairs, inv, bool(cfg["dispersion"]["file"]))
        rule = (
            "supplied periods plus the native inversion grid"
            if P.external_periods(tab, kind).size
            else "every %d-th of the 1-2-5 grid of frequencies and both ends" % P.INV_EVERY
        )
        step.say(
            "%s velocity: %d periods, %s, %s"
            % (kind, len(ps), told_band(1 / ps[-1], 1 / ps[0], by_period(1 / np.array(ps))), rule)
        )
    step.say(
        "%d pairs, %d travel times (inv.data = %s)" % (len(recs), sum(len(r["values"]) for r in recs), inv["data"])
    )
    if sum(len(a) for a in avgs.values()) < 3:
        problem = "only %d periods of the inversion grid have %d pairs: too few for a 1-D model, which needs 3"
        raise too_few(
            problem % (sum(len(a) for a in avgs.values()), need_pairs),
            tab,
            avgs,
            need_pairs,
            inv,
            bool(cfg["dispersion"]["file"]),
        )
    if "phase" in periods:
        sides_differ_at(os.path.join(os.path.dirname(disp), "measurements.h5"), periods["phase"], step.say)
    smooth_steps(tab, avgs, need_pairs, step.say)
    lam_kind = "phase" if "phase" in avgs and len(avgs["phase"]) else "group"
    lam_min = float((avgs[lam_kind][:, 0] * avgs[lam_kind][:, 1]).min())
    hi, lo = (2, 3) if wave == "rayleigh" else (4, 6)  # Love: half of the sensitivity lies above 0.14-0.23 lambda
    step.say(
        "shortest wavelength: %.3g km (%s); shallowest depth constrained by the data ~%.3g-%.3g km "
        "(lambda/%d to lambda/%d; shallower nodes are controlled mainly by smoothing)"
        % (lam_min, lam_kind, lam_min / lo, lam_min / hi, lo, hi)
    )
    step.number("shallowest depth constrained by the data (km)", [round(lam_min / k, 2) for k in (lo, hi)])
    if inv["depths_km"] is not None:
        z = np.array(inv["depths_km"], float)
    else:
        z = np.array(
            step.derive(
                "inv.depths_km",
                [round(float(v), 3) for v in S.depth_nodes(avgs[lam_kind])],
                "from 0 in steps of max(shortest wavelength / 4, depth / 4) to the first node past "
                "the longest wavelength (the last node: fixed half-space), at round depths (first step "
                "1, 2 or 5 x 10^k km, then 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k km); wavelengths from the %s velocities"
                % lam_kind,
            )
        )
    T = np.concatenate([a[:, 0] for a in avgs.values()])
    d = np.concatenate([a[:, 1] for a in avgs.values()])
    npairs = np.concatenate([a[:, 2] for a in avgs.values()])
    grp = np.concatenate([np.full(len(a), kind == "group") for kind, a in avgs.items()])
    loss = (inv["qs"], float(inv["qs_reference_hz"] or 1), z, wave, P.vp_vs(cfg))
    if inv["start_model_file"]:
        mz, mv = S.read_node_model(inv["start_model_file"])
        if z[-1] > mz[-1] + 1e-6:
            raise RuntimeError("inv.start_model_file ends at %.3f km; the nodes reach %.3f km" % (mz[-1], z[-1]))
        vs = np.interp(z, mz, mv)
        step.say("starting model: %s interpolated to the nodes" % inv["start_model_file"])
        with open(step.path("start_fit.csv"), "w") as fh:
            fh.write("period_s,velocity,pairs,v_average_kms,v_start_model_kms\n")
            for kind, a in avgs.items():
                for t, v, n in a:
                    fh.write("%.6f,%s,%d,%.5f,\n" % (t, kind, n, v))
    else:
        step.say(
            "starting model: 1-D inversion of the average curve%s, %d velocities at %d periods, for Vs at %d depth nodes"
            % ("s" if len(avgs) > 1 else "", len(T), len(np.unique(T)), len(z))
        )
        invert = partial(S.invert1d, z=z, log=step.say, group=grp, vp_vs=P.vp_vs(cfg), wave=wave)
        if inv["qs"] is None:
            vs, pred, hist = invert(T, d)
            if step.folder == DIR and wave == "rayleigh" and not grp.any():
                error = average_curve_error(tab, T, d)
                S.low_velocity_evidence(T, d, z, vs, pred, len(hist), error, log=step.say, vp_vs=P.vp_vs(cfg))
        else:
            vs, pred = attenuation.start_model(T, d, grp, invert, *loss)
        with open(step.path("start_fit.csv"), "w") as fh:
            fh.write("period_s,velocity,pairs,v_average_kms,v_start_model_kms\n")
            for t, g_, n, a, b in zip(T, grp, npairs, d, pred):
                fh.write("%.6f,%s,%d,%.5f,%.5f\n" % (t, "group" if g_ else "phase", n, a, b))
        step.number("1-D fit rms (km/s)", round(float(np.sqrt(np.mean((d - pred) ** 2))), 4))
        step.number("1-D relative fit rms (%)", round(100 * float(np.sqrt(np.mean(((d - pred) / d) ** 2))), 3))
    np.savetxt(step.path("start_model.csv"), np.c_[z, vs], fmt="%.4f,%.5f", header="depth_km,vs_kms", comments="")
    if inv["qs"] is not None:
        periods, seen = attenuation.correct(recs, periods, vs, *loss)
        step.number("mean Q seen at each period (s)", seen)
        step.say(
            "attenuation (inv.qs): its dispersion is taken out; Vs is that at %g Hz, and the periods below are shifted"
            " from the measured ones by the same small factor" % loss[1]
        )
    spacing = grid_spacing(step, inv, tab, lam_kind)
    inv["vs_min"] = (
        inv["vs_min_kms"]
        if inv["vs_min_kms"] is not None
        else step.derive(
            "inv.vs_min_kms",
            round_step(0.6 * float(vs.min()), "down"),
            "0.6 x the slowest Vs of the starting model, rounded down",
        )
    )
    inv["vs_max"] = (
        inv["vs_max_kms"]
        if inv["vs_max_kms"] is not None
        else step.derive(
            "inv.vs_max_kms",
            min(round_step(1.4 * float(vs.max()), "up"), VS_LIMIT),
            "1.4 x the fastest Vs of the starting model, rounded up, at most %g" % VS_LIMIT,
        )
    )
    if not inv["vs_min"] < inv["vs_max"]:  # one bound given, the other from the starting model
        raise C.ConfigError(
            "inv.vs_min_kms %g is not below inv.vs_max_kms %g" % (float(inv["vs_min"]), float(inv["vs_max"]))
        )
    pdir = step.path(PROJECT)
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
    os.makedirs(pdir)
    info = P.write_surfdata(recs, os.path.join(pdir, "surfdata.dat"), wave)
    g = P.grid(info["stations"], spacing)
    P.write_control(os.path.join(pdir, "DSurfTomo.in"), g, len(z), info["nsrc"], inv, periods, wave=wave)
    P.write_model(os.path.join(pdir, "MOD"), z, vs, g)
    P.write_topography(pdir, cfg, g, periods)
    step.say(
        "grid: %d x %d nodes (latitude x longitude) every %.3g km, %d depth nodes; %d travel times"
        % (g["nx"], g["ny"], spacing, len(z), info["travel_times"])
    )
    if lam_kind == "phase":
        step.say("  " + small_bodies(inv["travel_times"], lam_min))
    n_inner = (g["nx"] - 2) * (g["ny"] - 2) * (len(z) - 1)
    if inv["grid_km"] is None and n_inner > 25000:
        near = float(np.median(nearest_neighbour_km(*np.array(info["stations"])[:, ::-1].T)))
        step.say(
            "  large automatic grid: %d unknowns for %d travel times, %.3g nodes per median station spacing "
            "(%.3g km). The grid follows the wavelengths, not the stations; a larger inv.grid_km is faster"
            % (n_inner, info["travel_times"], near / spacing, near)
        )
    if wave == "love" and "phase" in all_kinds:
        c = [v for r in recs for (kind, _), v in r["values"].items() if kind == "phase"]
        note_faster_than_half_space(step, np.array(c), float(vs[-1]))
    return pdir, z, vs


def small_bodies(travel_times, wavelength):
    """What the phase travel times cannot tell about small bodies, for the shortest wavelength (km) of the data."""
    if travel_times == "rays":
        return (
            "bodies narrower than a wavelength (the shortest: %.3g km) come out too weak along rays; inv.travel_times:"
            " waves computes the waves around them" % wavelength
        )
    return (
        "of bodies narrower than about 0.3 wavelengths (of the shortest: %.3g km) the data give the area times the"
        " velocity change, not each of them" % (0.3 * wavelength)
    )


def constants(step, wave):
    """The fixed constants of the inversion, in params.yaml (the values are those of the code)."""
    from . import dsurf_main

    for key, value, basis in (
        (
            "inversion frequencies",
            "every %d-th of the measurement grid" % P.INV_EVERY,
            "1, 1.5, 2, 3, 4, 5, 7.5 x 10^k Hz: "
            "nearly independent values for Gaussian filters of alpha 5 (project.INV_EVERY)",
        ),
        (
            "1-D starting model: smoothing",
            S.SMOOTH[wave],
            "RMS relative velocity misfit per unit of the pseudo-Huber depth gradient of ln Vs (start_model.SMOOTH)",
        ),
        ("1-D starting model: damping", S.DAMP, "damping of each Gauss-Newton step (start_model.DAMP)"),
        (
            "1-D starting model: iterations",
            S.ITERATIONS,
            "at most; stops when no step changes ln Vs by more than %g" % S.CONVERGED,
        ),
        ("1-D starting model: largest step", S.MAX_STEP, "of ln Vs per iteration (start_model.MAX_STEP)"),
        (
            "1-D starting model: initial Vs",
            "%.1f x the average velocity v at the depth v T / %d" % S.START_RULE[wave][::-1],
            "wavelength-depth approximation for initial models (%s)"
            % {"rayleigh": "Foti et al. 2018", "love": "Love waves: Haney & Tsai 2020"}[wave],
        ),
        ("sublayers per node interval", S.MINTHK, "depth kernels; DSurfTomo's manual default (range 2-5)"),
        (
            "largest Vs change per iteration (km/s)",
            float(dsurf_main.MAX_STEP),
            "DSurfTomo main.f90 lines 521-526; one factor for the whole update (SimPEG)",
        ),
        ("grid margin (cells)", P.MARGIN_CELLS, "inner nodes beyond the stations on each side (project.MARGIN_CELLS)"),
    ):
        step.constant(key, value, basis)


def solve(pdir, n_cores, step, vp_vs=0.0):
    from . import dsurf_main

    step.say("3-D inversion (%d threads); DSurfTomo's own log: %s/DSurfTomo.in.log" % (n_cores, PROJECT))
    timings = dsurf_main.run(
        pdir,
        "DSurfTomo.in",
        n_cores,
        dws_file="dws.txt",
        screen=Progress(step.say),
        write_iterations=False,
        vp_vs=vp_vs,
    )
    step.number("iterations", len(timings))
    step.number("end of the iterations", timings[-1]["end"])
    if step.cfg["data"]["array"] == "line" and timings[-1]["end"].startswith("NOT CONVERGED"):
        last_line_update(pdir, step, timings[-1]["last_update"])
    note_without_mode(step, timings[-1]["without_mode"])
    step.number("travel times downweighted in the last iteration", timings[-1]["downweighted"])
    step.number(
        "time per iteration, median (s)",
        {
            name: round(float(np.median([t[k] for t in timings])), 1)
            for name, k in (("depth kernels", "senk"), ("travel times", "traveltime"), ("solve", "lsmr"))
        },
    )
    step.number(
        "LSMR iterations", [min(t["lsmr_iterations"] for t in timings), max(t["lsmr_iterations"] for t in timings)]
    )
    from .dsurf_main import LSMR_NOT_CONVERGED

    step.number("iterations whose LSMR did not converge", sum(t["lsmr_istop"] in LSMR_NOT_CONVERGED for t in timings))


def last_line_update(pdir, step, last_update):
    """Describe the last accepted model change where a line array has stations and elsewhere, by depth."""
    if last_update is None:
        return
    from ..plotting.inv_figures import surfdata_stations
    from . import dsurf_input
    from .checker import near_stations

    iteration, change = last_update
    nodes, dws = model_table(pdir, "DSurfTomo.inMeasure.dat")
    c = dsurf_input.read_control(os.path.join(pdir, "DSurfTomo.in"))
    near = near_stations(nodes[:, :2], surfdata_stations(pdir), dict(dvxd=c.dvxd, dvzd=c.dvzd))
    change = change.ravel()
    step.say(
        "  last accepted update (iteration %d): RMS relative velocity change (%% of the previous model)" % iteration
    )
    step.say("  near the line: within half a horizontal grid spacing of a station in the inversion")
    step.say("  depth (km)    near the line    other nodes    DWS = 0 (final model)")
    for depth in np.unique(nodes[:, 2]):
        at = nodes[:, 2] == depth
        values = []
        for mask in (near, ~near, dws == 0):
            selected = change[at & mask]
            values.append("%.3g" % np.sqrt(np.mean(selected**2)) if selected.size else "-")
        step.say("  %10g %16s %14s %22s" % (depth, *values))


def note_faster_than_half_space(step, c, half_space):
    """How many of the measured Love-wave velocities c no model over this half-space can fit."""
    share = 100 * float(np.mean(c > half_space))
    step.number("measured velocities faster than the half-space (%)", round(share, 1))
    if share > 0:
        step.say(
            "  note: %.1f %% of the measured velocities are faster than the half-space (%.3f km/s), which no model above it"
            " can fit; a deeper and faster half-space, e.g. the depth nodes and the starting model of the Rayleigh waves of"
            " the array (inv.depths_km, inv.start_model_file), would let it" % (share, half_space)
        )


def note_without_mode(step, columns):
    """What the Love waves of the final model say where they are not slower than the half-space."""
    if columns:
        step.number("columns without a Love mode at some period", columns)
        step.say(
            "  note: %d columns of the model are too fast for a Love mode at some of the periods: these periods get the velocity"
            " of the half-space there and say nothing about the column; a faster or deeper half-space"
            " (inv.start_model_file, inv.depths_km) would let them" % columns
        )


class Progress:
    """Screen of dsurf_main for SWANT: the stages of every iteration (depth kernels and travel times, solution) and its
    residuals (the full screen output is in DSurfTomo.in.log)."""

    def __init__(self, say):
        self.say, self.buf, self.it = say, "", 0

    def write(self, text):
        self.buf += text
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            if "computing sensitivity matrix" in line:
                self.say("  depth kernels and travel times")
            elif line.startswith(" iterations with the travel times of"):
                self.say(" " + line)
            elif "solving the linear system" in line:
                self.it += 1
                self.say("  iteration %d: solving the linear system (LSMR)" % self.it)
            elif "does not lower the objective" in line or line.startswith(" converged:"):
                self.say("  iteration %d:%s" % (self.it, line))
            elif line.startswith(" end of the iterations:"):
                self.say(" " + line)
            elif line.startswith(" final model:"):
                mean, std = line.split(":")[2].split()[:2]
                self.say("  final model: residuals after weighting, mean %s, standard deviation %s" % (mean, std))
            elif "LSMR stopped before converging" in line:
                self.say("  iteration %d:%s" % (self.it, line))
            elif "th iteration" in line:  # counted above (DSurfTomo's I2 prints ** from the 100th)
                pass
            elif "rms of residual" in line:
                mean, std = line.split(":")[1].split()[:2]
                self.say(
                    "  iteration %d: residuals after weighting, mean %s, standard deviation %s" % (self.it, mean, std)
                )

    def flush(self):
        pass


def model_table(pdir, name):
    """Inverted model (lon lat depth Vs) and the DWS of its nodes."""
    a = np.loadtxt(os.path.join(pdir, name), ndmin=2)[:, :4]
    dws = (
        np.loadtxt(os.path.join(pdir, "dws.txt"), ndmin=2)[:, 3]
        if os.path.exists(os.path.join(pdir, "dws.txt"))
        else np.full(len(a), np.nan)
    )
    return a, dws


def residual_table(pdir):
    """Per period: travel times, kept by the rejection for the final model, rms (start/final) and variance reduction
    (%) of the travel times kept for both models, rel rms (%) and robust standard deviation of those kept for the
    final model."""
    from . import dsurf_input

    pr = dsurf_input.read_project(pdir)
    per = pr.measurements.row_periods()
    first = np.loadtxt(os.path.join(pdir, "residualFirst.dat"), ndmin=2)
    last = np.loadtxt(os.path.join(pdir, "residualLast.dat"), ndmin=2)
    rows = []
    nrc = len(pr.control.periods_rc)
    for k, t in enumerate(pr.control.periods_all, start=1):
        m = per == k
        k1, both = m & (last[:, 5] > 0), m & kept_both(first, last)
        r1 = last[k1, 2] - last[k1, 1]
        rms0, rms1 = _rms(first[both, 2] - first[both, 1]), _rms(last[both, 2] - last[both, 1])
        vr = 100.0 * (1.0 - (rms1 / rms0) ** 2) if np.isfinite(rms0) and rms0 > 0 and np.isfinite(rms1) else np.nan
        rel1 = 100.0 * _rms(r1 / np.maximum(last[k1, 2], 1e-9)) if r1.size else np.nan
        rows.append(
            (
                t,
                int(k > nrc),
                int(m.sum()),
                int(k1.sum()),
                rms0,
                rms1,
                vr,
                rel1,
                1.4826 * float(np.median(np.abs(r1 - np.median(r1)))) if r1.size else np.nan,
            )
        )
    return np.array(rows), first, last


def kept_both(first, last):
    """The travel times kept by the rejection for the starting and for the final model: the fit of both is compared
    on the same data."""
    return (first[:, 5] > 0) & (last[:, 5] > 0)


def _rms(r):
    return float(np.sqrt(np.mean(r**2))) if r.size else np.nan


def with_half_space(pdir, a, dws):
    """The inverted nodes (DSurfTomo's model file: all depths but the last) and below them the fixed half-space of
    MOD at the last depth node (DWS 0): the whole layered model, which a 3-D reference (disp.reference_file) reads
    back as such; without it the deepest inverted layer would be taken as the half-space."""
    from . import dsurf_input

    c = dsurf_input.read_control(os.path.join(pdir, "DSurfTomo.in"))
    depths, mod = dsurf_input.read_model(os.path.join(pdir, "MOD"), c.nx, c.ny, c.nz)
    n = (c.nx - 2) * (c.ny - 2)  # nodes per depth, in the order of model_lines (longitude, then latitude)
    half = np.c_[a[-n:, :2], np.full(n, round(float(depths[-1]), 5)), mod[-1, 1:-1, 1:-1].ravel()]
    return np.r_[a, half], np.r_[dws, np.zeros(n)]


def at_limits(pdir, v):
    """How many of the inverted Vs v sit at DSurfTomo's velocity bounds (inv.vs_min_kms, inv.vs_max_kms; each update
    is clipped to them) -> (bounds, [at the lower, at the upper])."""
    from . import dsurf_input

    c = dsurf_input.read_control(os.path.join(pdir, "DSurfTomo.in"))
    lo, hi = float(c.minvel), float(c.maxvel)
    return (lo, hi), [int((v <= lo * (1 + 1e-4)).sum()), int((v >= hi * (1 - 1e-4)).sum())]


def results(pdir, out, z, vs, step):
    a, dws = with_half_space(pdir, *model_table(pdir, "DSurfTomo.inMeasure.dat"))
    base = np.interp(a[:, 2], z, vs)
    np.savetxt(
        os.path.join(out, "vs_model.csv"),
        np.c_[a, 100 * (a[:, 3] / base - 1), dws],
        fmt=("%.6f", "%.6f", "%.4f", "%.5f", "%.3f", "%.6g"),
        delimiter=",",
        header="lon,lat,depth_km,vs_kms,dvs_percent,dws",
        comments="",
    )
    write_csv_model(os.path.join(out, "vs_model.csv"), step.cfg["data"]["wave"])
    rows, first, last = residual_table(pdir)
    with open(os.path.join(out, "residuals.csv"), "w") as fh:
        fh.write(
            "period_s,velocity,travel_times,kept_final,rms_start_s,rms_final_s,"
            "var_reduction_pct,rms_rel_final_pct,robust_sd_final_s\n"
        )
        for r in rows:
            fh.write("%.6f,%s,%d,%d,%.6f,%.6f,%.1f,%.2f,%.6f\n" % (r[0], "group" if r[1] else "phase", *r[2:]))
            if np.isfinite(r[6]) and r[6] < 0:
                step.say(
                    "  note: %.4g s (%d pairs) final rms %.1f ms > start %.1f ms" % (r[0], r[2], 1e3 * r[5], 1e3 * r[4])
                )
    both, k1 = kept_both(first, last), last[:, 5] > 0
    rms0 = _rms(first[both, 2] - first[both, 1])
    rms1 = _rms(last[both, 2] - last[both, 1])
    vr = 100.0 * (1.0 - (rms1 / rms0) ** 2) if rms0 > 0 else np.nan
    rel1 = 100.0 * _rms((last[k1, 2] - last[k1, 1]) / np.maximum(last[k1, 2], 1e-9))
    rms0_all = _rms(first[:, 2] - first[:, 1])
    rms1_all = _rms(last[:, 2] - last[:, 1])
    step.number("travel times", int(len(last)))
    step.number("rms residual of the starting model (s)", round(rms0, 5))
    step.number("rms residual of the final model (s)", round(rms1, 5))
    step.number("variance reduction (kept, %)", round(vr, 1))
    step.number("relative rms residual of the final model (kept, %)", round(rel1, 2))
    step.number("rms residual of all travel times, start-final (s)", [round(rms0_all, 5), round(rms1_all, 5)])
    v = a[a[:, 2] < a[:, 2].max(), 3]  # the inverted nodes, without the fixed half-space
    name = P.VS[step.cfg["data"]["wave"]]
    step.number("%s values inverted for" % name, int(len(v)))
    step.number("%s range of the model (km/s)" % name, [round(float(v.min()), 3), round(float(v.max()), 3)])
    (lo, hi), n = at_limits(pdir, v)
    step.number("inverted nodes at the %s limits (lower, upper)" % name, n)
    if any(n):
        step.say(
            "  note: %d of %d inverted nodes at the lower %s limit %g km/s, %d at the upper %g km/s: the model is"
            " clipped there (inv.vs_min_kms, inv.vs_max_kms)" % (n[0], len(v), name, lo, n[1], hi)
        )
