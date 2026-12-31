"""Rayleigh phase travel times -> Vsv and 2-psi anisotropy (after swant disp).

The null test follows Liu et al. (2019), Fig. S9, and Kästle et al. (2022), Fig. 7:
travel times through the recovered isotropic model, Gaussian errors from the isotropic
residuals per period, and the same inversion from the same starting model.
The recovered isotropic model may be too smooth to reproduce real leakage.

In model.csv and period_maps.csv, strength_percent and false_strength_percent are
half the peak-to-peak variation, in percent; fast_direction_deg is clockwise from
north, modulo 180 degrees. A value of 1 in interpretable marks sufficient coverage
and strength at a distinguishable depth/period. The fixed half-space has no
interpretable anisotropy.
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
    """For each depth (or period), compare only the nodes with sufficient azimuth coverage.

    The decision is a practical rule set for SWANT: the median must exceed the null
    model's 95th percentile. It is not a literature-derived significance test.
    """
    covered = bins > COVERAGE
    median, threshold = np.full(len(strength), np.nan), np.full(len(strength), np.nan)
    for k, seen in enumerate(covered):
        if seen.any():
            median[k] = np.median(strength[k][seen])
            threshold[k] = np.percentile(false_strength[k][seen], 95)
    distinguishable = median > threshold
    low = strength <= threshold[:, None, None]
    valid = covered & distinguishable[:, None, None] & (strength > threshold[:, None, None])
    return median, threshold, distinguishable, low, valid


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
            "false signal percentile", 95, "SWANT decision rule: the covered-node median must exceed this value"
        )
        step.say("strength in percent (half peak-to-peak); fast direction in degrees clockwise from north")
        step.say(
            "a depth is distinguishable when the median strength exceeds the 95th percentile of false strength at nodes with > 10 of 12 azimuth bins"
        )
        step.say("the isotropic model used for the test is smoothed and can underestimate leakage from real structure")
        workers, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (workers, how))
        pdir, _, _ = prepare(cfg, step, disp)
        from ..plotting.inv_figures import surfdata_stations
        from ..plotting.maps import hull_ring

        sta = surfdata_stations(pdir)
        try:
            hull_ring([s["lon"] for s in sta.values()], [s["lat"] for s in sta.values()])
        except config.ConfigError:
            raise StepError(
                "the retained stations lie on a line; swant azimuthal requires an areal array (data.array: areal)"
            ) from None
        project = dsurf_input.read_project(pdir)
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
        write_periods(step, project, c, a, direction, false_a, np.array(period_bins), usable)
        step.draw()
        if not usable:
            raise StepError(
                "azimuthal anisotropy cannot be distinguished from the false signal at any depth; see data/depths.csv"
            )


def coordinates(project, levels):
    lon, lat = nodes(project.control)
    z, x, y = np.meshgrid(levels, lon, lat, indexing="ij")
    return x.ravel(), y.ravel(), z.ravel()


def write_tables(step, project, vsv, amp, phi, false, bins):
    median, threshold, good, low, mask = interpret(amp, false, bins)
    depth = project.depths[:-1]
    for z, m, t, ok in zip(depth, median, threshold, good):
        step.say(
            "depth %.4g km: median %.3g %%, false signal p95 %.3g %%: %s"
            % (z, m, t, "distinguishable" if ok else "cannot distinguish signal from false signal")
        )
    np.savetxt(
        step.path("depths.csv"),
        np.c_[depth, (bins > COVERAGE).sum(axis=(1, 2)), median, threshold, good],
        fmt=["%.9g", "%d", "%.9g", "%.9g", "%d"],
        delimiter=",",
        comments="",
        header="depth_km,covered_nodes,median_strength_percent,false_p95_percent,distinguishable",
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
    return bool(good.any())


def write_periods(step, project, phase, amp, phi, false, bins, usable):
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
        (mask & usable).ravel(),
    ]
    header = "lon,lat,period_s,phase_kms,strength_percent,fast_direction_deg,azimuth_bins,false_strength_percent,false_p95_percent,below_false_p95,interpretable"
    np.savetxt(step.path("period_maps.csv"), np.c_[tuple(cols)], fmt="%.9g", delimiter=",", header=header, comments="")
