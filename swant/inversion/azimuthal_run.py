"""Rayleigh phase travel times -> Vsv and 2-psi anisotropy (after swant disp).

The null test follows Liu et al. (2019), Fig. S9, and Kästle et al. (2022), Fig. 7:
travel times through the recovered isotropic model, Gaussian errors from the isotropic
residuals per period, and the same inversion from the same starting model.
The recovered isotropic model may be too smooth to reproduce real leakage: with the strong
structure under dense near-surface arrays the test missed half of the false signal, so
periods shorter than MIN_PERIOD are refused.

In model.csv and period_maps.csv, strength_percent and false_strength_percent are
half the peak-to-peak variation, in percent; fast_direction_deg is clockwise from
north, modulo 180 degrees. A value of 1 in interpretable marks sufficient coverage
and a strength above the false signal. The fixed half-space has no interpretable
anisotropy.
"""

import numpy as np

from .. import config, resources
from ..model_netcdf import write_csv_model
from ..step import Step, StepError, _finished, _plain, _record, input_files, need
from ..steps import STEPS
from . import dsurf_input, dsurf_kernels, dsurf_main
from . import project as P
from .azimuthal import INNER, AzimuthalInversion, azimuth_bins, relative_rms, strength_and_fast_direction
from .joint_run import nodes
from .run import constants, prepare

FOLDER = STEPS["azimuthal"].folder
SEED = 42
COVERAGE = 10  # strictly more than 10 of 12 bins (Kästle et al. 2022, > 300 degrees)
MIN_PERIOD = 5.0  # s, the shortest period of Liu et al. (2019), 5-40 s


def outdated(cfg):
    rec = _record(cfg, FOLDER)
    if rec.get("status") != "finished":
        raise StepError("no finished results of `swant azimuthal`: run `swant azimuthal` first")
    if rec["upstream"].get("3_disp") != _finished(cfg, "3_disp"):
        raise StepError("`swant disp` ran after `swant azimuthal`: run `swant azimuthal` again")
    changed = [
        "%s.%s" % (section, key)
        for section, keys in (
            ("inv", cfg["inv"]),
            ("azimuthal", cfg["azimuthal"]),
            ("data", ("wave", "array", "topography")),
        )
        for key in keys
        if rec.get(section, {}).get(key) != _plain(cfg[section][key])
    ]
    changed += [
        key + " (its contents)"
        for key, value in input_files(cfg, FOLDER).items()
        if rec.get("input_files_sha1", {}).get(key) != value
    ]
    if changed:
        raise StepError("%s changed since `swant azimuthal` ran: run `swant azimuthal` again" % ", ".join(changed))


def forward_period_azim(depths, vsv, gc, gs, periods, minthk, workers=1, vp_vs=0.0):
    """Phase speed, half peak-to-peak (%) and fast direction (north clockwise), on the interior grid.

    Liu et al. (2019), FwdAzimuthalAniMap.f90: integrate the two components with K_G,
    then form the strength and direction from the phase-velocity perturbations.
    """
    k = dsurf_kernels.depth_kernels(
        depths, vsv, periods, minthk, workers=workers, interior_only=False, azim="ratio", vp_vs=vp_vs
    )
    phase = k.phase[:, 1:-1, 1:-1]
    kg = k.azim[:, 1:-1, 1:-1, :-1]
    cosine, sine = [np.einsum("tijk,ijk->tij", kg, q[INNER].transpose(1, 2, 0)) for q in (gc, gs)]
    strength, direction = strength_and_fast_direction(cosine, sine)
    return phase, 200 * strength / phase, direction


def residual_spread(observed, predicted, rows, periods):
    """Gaussian standard deviation (seconds), estimated from the isotropic residuals."""
    residual = observed.astype(float) - predicted
    return np.array(
        [1.4826 * np.median(abs(r - np.median(r))) for k in range(1, periods + 1) for r in [residual[rows == k]]]
    )


def interpret(strength, false_strength, bins):
    """At each depth (or period), mark the nodes with sufficient azimuth coverage whose strength exceeds the 95th
    percentile of the false strength at such nodes; false signal alone would exceed it at about 5 % of them.

    Returns the median strength, that percentile, the share of nodes above it (%), and the masks of the nodes not
    above it and of the interpretable ones.
    """
    covered = bins > COVERAGE
    median, threshold, share = np.full((3, len(strength)), np.nan)
    for k, seen in enumerate(covered):
        if seen.any():
            median[k] = np.median(strength[k][seen])
            threshold[k] = np.percentile(false_strength[k][seen], 95)
            share[k] = 100 * np.mean(strength[k][seen] > threshold[k])
    above = strength > threshold[:, None, None]
    return median, threshold, share, ~above, covered & above


def check_periods(periods):
    if min(periods) < MIN_PERIOD - 1e-6:
        raise StepError(
            "swant azimuthal is for regional networks: periods of %g s and longer (Liu et al. 2019), and these are"
            " %.3g-%.3g s. Under dense near-surface arrays strong structure looks like azimuthal anisotropy, and the"
            " no-anisotropy test does not show it. With enough longer periods, set the upper end of inv.band_hz to %g"
            % (MIN_PERIOD, min(periods), max(periods), 1 / MIN_PERIOD)
        )


def run(cfg):
    config.check_azimuthal(cfg)
    disp = need(cfg, "3_disp", "dispersion.csv")
    with Step(cfg, FOLDER, ["data", "inv", "azimuthal", "cores"]) as step:
        constants(step, "rayleigh")
        step.constant(
            "largest Vs change per iteration (km/s)",
            float(dsurf_main.MAX_STEP),
            "DAzimSurfTomo (Liu et al. 2019): limit Vs independently of Gc/L and Gs/L",
        )
        step.constant(
            "minimum occupied azimuth bins (exclusive)", COVERAGE, "Kästle et al. (2022): >300 degrees of coverage"
        )
        step.constant(
            "false signal percentile", 95, "SWANT rule: a node is interpretable when its strength exceeds this value"
        )
        step.say("strength in percent (half peak-to-peak); fast direction in degrees clockwise from north")
        step.constant("shortest period (s)", MIN_PERIOD, "Liu et al. (2019): 5-40 s")
        step.say(
            "a node is interpretable with > 10 of 12 azimuth bins and a strength above the 95th percentile of the false"
            " strength at such nodes of its depth"
        )
        step.say("the isotropic model used for the test is smoothed and can underestimate leakage from real structure")
        workers, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (workers, how))
        pdir, _, _ = prepare(cfg, step, disp)
        project = dsurf_input.read_project(pdir)
        check_periods(project.control.periods_rc)
        from ..plotting.inv_figures import surfdata_stations
        from ..plotting.maps import hull_ring

        sta = surfdata_stations(pdir)
        try:
            hull_ring([s["lon"] for s in sta.values()], [s["lat"] for s in sta.values()])
        except config.ConfigError:
            raise StepError(
                "the retained stations lie on a line; swant azimuthal requires an areal array (data.array: areal)"
            ) from None
        az = AzimuthalInversion(project, workers, P.vp_vs(cfg), say=step.say)
        weight, damping = (cfg["azimuthal"][key] for key in ("weight", "damping"))
        rows = project.measurements.row_periods()
        periods = project.control.periods_rc
        step.say("isotropic Vsv model")
        iso, _, _, state, n = az.isotropic()
        step.number("isotropic iterations", n)
        before = state.times
        sigma = residual_spread(az.observed, before, rows, len(periods))
        bins = azimuth_bins(project, state.raw_matrices[0])
        # Period coverage uses the paths of that period; take the maximum number
        # of occupied bins among the depths of the column.
        jac = state.raw_matrices[0]
        period_bins = []
        for k in range(1, len(periods) + 1):
            per_jac = jac.multiply((rows == k)[:, None]).tocsr()
            period_bins.append(azimuth_bins(project, per_jac).max(axis=0))
        del state, jac, per_jac
        step.say("joint Vsv and azimuthal anisotropy")
        vsv, gc, gs, state, n = az.release(iso, weight, damping)
        step.number("anisotropic iterations", n)
        after = state.times
        del state
        step.number("relative residual (rms, %)", [100 * relative_rms(t, az.observed) for t in (before, after)])
        np.savetxt(
            step.path("residuals.csv"),
            np.c_[periods[rows - 1], az.observed, before, after],
            fmt="%.9g",
            delimiter=",",
            header="period_s,observed_s,isotropic_s,anisotropic_s",
            comments="",
        )
        np.savetxt(
            step.path("noise.csv"),
            np.c_[periods, sigma],
            fmt="%.9g",
            delimiter=",",
            header="period_s,sigma_s",
            comments="",
        )
        step.say(
            "automatic no-anisotropy test: synthetic travel times through the isotropic model; repeating both inversions"
        )
        step.constant("random seed", SEED, "repeatable Gaussian noise for the no-anisotropy test")
        synthetic = AzimuthalInversion(project, workers, P.vp_vs(cfg), say=step.say)
        times = az.synthetic_times(iso)
        synthetic.observed = (times + np.random.default_rng(SEED).standard_normal(len(times)) * sigma[rows - 1]).astype(
            np.float32
        )
        if np.any(synthetic.observed <= 0):
            raise StepError(
                "the residual spread gives non-positive synthetic travel times; check the dispersion measurements"
            )
        syn_iso, _, _, state, n = synthetic.isotropic()
        step.number("synthetic isotropic iterations", n)
        del state
        syn_vs, syn_gc, syn_gs, state, n = synthetic.release(syn_iso, weight, damping)
        step.number("synthetic anisotropic iterations", n)
        del state
        amp, phi = strength_and_fast_direction(gc[INNER], gs[INNER])
        false_amp, _ = strength_and_fast_direction(syn_gc[INNER], syn_gs[INNER])
        usable = write_tables(step, project, vsv, amp * 100, phi, false_amp * 100, bins)
        args = (periods, project.control.minthk, workers, P.vp_vs(cfg))
        c, a, direction = forward_period_azim(project.depths, vsv, gc, gs, *args)
        _, false_a, _ = forward_period_azim(project.depths, syn_vs, syn_gc, syn_gs, *args)
        write_periods(step, project, c, a, direction, false_a, np.array(period_bins))
        step.draw()
        if not usable:
            raise StepError(
                "no node has enough azimuth coverage and a strength above the false signal; see data/depths.csv"
            )


def coordinates(project, levels):
    lon, lat = nodes(project.control)
    z, x, y = np.meshgrid(levels, lon, lat, indexing="ij")
    return x.ravel(), y.ravel(), z.ravel()


def write_tables(step, project, vsv, amp, phi, false, bins):
    median, threshold, share, low, mask = interpret(amp, false, bins)
    depth = project.depths[:-1]
    for row in zip(depth, median, threshold, share):
        step.say(
            "depth %.4g km: median %.3g %%, false signal p95 %.3g %%; %.0f %% of the covered nodes above it (5 %% with"
            " false signal alone)" % row
        )
    np.savetxt(
        step.path("depths.csv"),
        np.c_[depth, (bins > COVERAGE).sum(axis=(1, 2)), median, threshold, share],
        fmt=["%.9g", "%d", "%.9g", "%.9g", "%.9g"],
        delimiter=",",
        comments="",
        header="depth_km,covered_nodes,median_strength_percent,false_p95_percent,share_above_percent",
    )
    # The half-space is fixed; include its Vsv but mark its anisotropy as unavailable.
    shape = vsv[:, 1:-1, 1:-1].shape

    def pad(a, value):
        return np.concatenate([a, np.full((1, *shape[1:]), value)]).ravel()

    limits = np.broadcast_to(threshold[:, None, None], amp.shape)
    cols = [
        *coordinates(project, project.depths),
        vsv[:, 1:-1, 1:-1].ravel(),
        pad(amp, np.nan),
        pad(phi, np.nan),
        pad(bins, 0),
        pad(false, np.nan),
        pad(limits, np.nan),
        pad(low, 0),
        pad(mask, 0),
    ]
    header = "lon,lat,depth_km,vsv_kms,strength_percent,fast_direction_deg,azimuth_bins,false_strength_percent,false_p95_percent,below_false_p95,interpretable"
    np.savetxt(step.path("model.csv"), np.c_[tuple(cols)], fmt="%.9g", delimiter=",", header=header, comments="")
    write_csv_model(step.path("model.csv"), "rayleigh")
    return bool(mask.any())


def write_periods(step, project, phase, amp, phi, false, bins):
    _, threshold, _, low, mask = interpret(amp, false, bins)
    limits = np.broadcast_to(threshold[:, None, None], amp.shape)
    cols = [
        *coordinates(project, project.control.periods_rc),
        phase.ravel(),
        amp.ravel(),
        phi.ravel(),
        bins.ravel(),
        false.ravel(),
        limits.ravel(),
        low.ravel(),
        mask.ravel(),
    ]
    header = "lon,lat,period_s,phase_kms,strength_percent,fast_direction_deg,azimuth_bins,false_strength_percent,false_p95_percent,below_false_p95,interpretable"
    np.savetxt(step.path("period_maps.csv"), np.c_[tuple(cols)], fmt="%.9g", delimiter=",", header=header, comments="")
