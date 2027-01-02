"""Step 3 (swant disp): reference curve, phase and group velocities of every pair.

Results in OUTPUT/3_disp/data (the figures in OUTPUT/3_disp/figures):
  reference.csv            the reference curve used, its group velocity and the F-J picks
  reference_input_NAME     a copy of disp.reference_file (model or curve) as this run read it
  fj.h5                    the F-J spectrum (frequencies, velocities, max(I, 0)); with areal subarrays,
                           local/{lon,lat,c,picked,diameter,stations} (node curves, local or fallback, and windows);
                           with line windows, local/{position_km,lon,lat,freqs,c,picked,picks,array_c,window_km,
                           span_km,image,alias_hz} (along-axis distance from the first node, actual references and
                           raw picks, array curve, nominal window lengths and selected pair spans, normalised
                           spectra [node,frequency,velocity], and spatial alias onset, NaN when absent)
  measurements.h5          every pair and frequency: phase velocity c, sigma (jackknife), reason; group velocity u,
                           u_sigma, reason_u; snr (reasons: bit masks, swant.dispersion.REASONS); side: the
                           branch measured per pair (0 symmetric component, 1 positive lags, -1 negative lags);
                           side_gap: cycles between the phases of the two lag sides; with
                           disp.direction_correction direction_bias (c is already divided by 1 + it) and
                           noise_energy [frequency, noise_azimuth_deg: where the noise comes from], mean 1; with
                           disp.higher_mode_model mode_delay (s; already taken off the phase times
                           behind c, NaN: not corrected) and mode_strength [frequency]
  dispersion.csv           the accepted values, one row per pair and frequency where c or U was accepted (the other
                           left empty when rejected): the input of `swant inv`; with data.topography the
                           velocities are those along the ground, and stretch_c, stretch_u the lengths there over
                           dist_km for the phase and the group (swant.topography)
  median_vs_reference.csv  per frequency: accepted pairs, their median c and U, and the reference
  rejections.csv           per frequency, of the pairs with a correlation: the share (%) of the accepted phase and group
                           velocities, and of the values rejected under the first of their reasons in the order of the
                           checks (swant.dispersion.REASONS)
  reference_check.csv      the reference against the phase velocity integrated from the measured group velocities
                           (swant.reference_check); no rows when too few pairs have both velocities
  two_leg_check.csv        per frequency, the phase times against the sum of two legs through a station between
                           (swant.leg_check): accepted values, those that can be checked, median and 68th percentile
                           of the difference in cycles, percentage of half a cycle or more
The log compares the accepted phase velocities with those of the dispersion.csv of the previous run (if any).
"""

import csv
import glob
import json
import math
import os
import shutil
import tempfile
from contextlib import ExitStack

import h5py
import numpy as np

from . import config as C
from . import (
    disp_pairs,
    disp_qc,
    fj,
    ftan,
    higher_mode,
    leg_check,
    noise_direction,
    read_correlations,
    read_dispersion,
    reference,
    reference_check,
    resources,
    ridge_check,
    stations,
    topography,
)
from . import dispersion as D
from .inversion import project as P
from .periods import by_period, told, told_band
from .plotting import disp_figures
from .signal import grid_freqs
from .step import Step, data_dir, need


def measurement_band(cfg, step):
    """disp.fmin_hz / fmax_hz, or the correlation band narrowed so that the Gaussian filters of the edge
    frequencies reach half gain inside it, f (1 -+ sqrt(ln 2 / alpha)), alpha = 5, the widest filters (short paths); the frequencies of the 1-2-5 grid inside
    (swant.signal.grid_freqs: 1.0, 1.1, ... 2.0, 2.2, ... 5.0, 5.5, ... x 10^k Hz, neighbours 4-10 % apart: about the
    constant relative spacing of AFTAN's and EGFAnalysisTimeFreq's log-spaced grids, in round numbers)."""
    d, c = cfg["disp"], cfg["cc"]
    half = math.sqrt(math.log(2) / ftan.ALPHA_TABLE[1][0])
    lo_raw = float(d["fmin_hz"]) if d["fmin_hz"] is not None else float(c["fmin_hz"]) / (1 - half)
    hi_raw = float(d["fmax_hz"]) if d["fmax_hz"] is not None else float(c["fmax_hz"]) / (1 + half)
    f = grid_freqs(lo_raw, hi_raw)
    if f.size < 3:
        raise C.ConfigError("measurement band %.4g-%.4g Hz holds fewer than 3 frequencies" % (lo_raw, hi_raw))
    if d["fmin_hz"] is None:
        step.derive(
            "disp.fmin_hz",
            float(f[0]),
            "lowest 1-2-5 grid frequency >= cc.fmin_hz / (1 - sqrt(ln 2 / alpha))",
        )
    if d["fmax_hz"] is None:
        step.derive(
            "disp.fmax_hz",
            float(f[-1]),
            "highest 1-2-5 grid frequency <= cc.fmax_hz / (1 + sqrt(ln 2 / alpha))",
        )
    return f


# fj.h5 of other formats is not reused: none (SWANT <= 3.2), |I|; 2, Love waves with kernels unbounded at short distances
FJ_FORMAT = 3


def _reusable_fj(path, stack_path, freqs, c_scan, max_dist, fj_method="fj", exclude_pairs=(), kind="ZZ"):
    if not os.path.exists(path):
        return None
    st = os.stat(stack_path)
    want_dist = -1.0 if max_dist is None else float(max_dist)
    try:
        with h5py.File(path, "r") as h:
            same = (
                h.attrs.get("fj_format") == FJ_FORMAT
                and "topography" not in h.attrs
                and h.attrs.get("fj_method", "fj") == fj_method
                and h.attrs.get("fj_correlations", None if kind == "ZR-RZ" else kind) == kind
                and h.attrs.get("exclude_pairs", "[]") == json.dumps(sorted(exclude_pairs))
                and h.attrs.get("stack_size") == st.st_size
                and h.attrs.get("stack_mtime") == st.st_mtime_ns
                and float(h.attrs.get("fj_max_distance_km", -2.0)) == want_dist
                and h["freqs"].shape == freqs.shape
                and np.allclose(h["freqs"][:], freqs, rtol=0, atol=1e-9)
                and h["c"].shape == c_scan.shape
                and np.allclose(h["c"][:], c_scan, rtol=0, atol=1e-9)
            )
            return h["image"][:] if same else None
    except (OSError, KeyError):
        return None


def selected_stack(stack, path, count):
    """A temporary view of the same stack with zero counts for excluded pairs. Preserve row indices for daily stacks."""
    with h5py.File(stack, "r") as source, h5py.File(path, "w") as selected:
        selected.attrs.update(source.attrs)
        for name in source:
            if name != "count":
                selected[name] = h5py.ExternalLink(os.path.abspath(stack), "/" + name)
        selected["count"] = count
    return path


def write_local(h, local):
    """Write the local reference, keeping the existing areal layout. Compress spectra by node for plotting."""
    for key, values in local.items():
        if key == "image":
            h.create_dataset(
                "local/image", data=values, compression="gzip", shuffle=True, chunks=(1, *values.shape[1:])
            )
        else:
            h["local/" + key] = values


def settings(cfg):
    d = cfg["disp"]
    love = {"love": True} if cfg["data"]["wave"] == "love" else {}
    return love | dict(
        group_window=float(d["group_window"]),
        snr_min=float(d["snr_min"]),
        min_wavelengths=float(d["min_wavelengths"]),
        group_min_wavelengths=float(d["group_min_wavelengths"]),
        reference_error=float(d["reference_error"]),
        max_jackknife_rel=None if d["max_jackknife_rel"] is None else float(d["max_jackknife_rel"]),
        slip_cycles=float(d["slip_cycles"]),
        min_points=int(d["min_points"]),
        tomographic_qc=bool(d["tomographic_qc"]),
        direction_correction=bool(d["direction_correction"]),
        higher_mode_model=d["higher_mode_model"],
        branch=d["branch"],
        alpha_mode=d["alpha_mode"],
        phase_match_isolate=bool(d["phase_match_isolate"]),
    )


def run(cfg):
    C.check_disp(cfg)
    imported, imported_coords = ({}, {})
    if cfg["dispersion"]["file"] and not cfg["dispersion"]["merge"]:
        imported, imported_coords = read_dispersion.read(cfg)
        return read_dispersion.run(cfg, imported, imported_coords)
    stack = need(cfg, "2_cc", "stack.h5")
    if cfg["dispersion"]["file"]:
        imported, imported_coords = read_dispersion.read(cfg)
    with h5py.File(stack, "r") as h:  # the days of this stack
        day_files = [data_dir(cfg, "2_cc", "days", d) for d in h["days"][:].astype(str)]
        stated, shown = h.attrs.get("convention"), h.attrs.get("data_convention")
        parts = [k for k in ("ccf", "ccf_rr") if k in h]
        one_sided = h.attrs.get("one_sided", False)
        cross = cfg["disp"]["fj_correlations"] == "ZR-RZ"
        if cross:
            if not all(key in h for key in ("ccf_zr", "ccf_rz", "count_cross")):
                raise C.ConfigError(
                    "disp.fj_correlations: ZR-RZ needs ccf_zr, ccf_rz and count_cross in stack.h5; set cc.horizontal_config and run `swant cc`"
                )
            parts = ["ccf_zr", "ccf_rz"]
            kind = "ZR-RZ"
            cross_count = h["count_cross"][:]
        elif cfg["data"]["wave"] == "love":
            kind = "TT-RR" if "ccf_rr" in h else "TT"
        else:
            kind = "ZZ"
    if one_sided and cfg["disp"]["direction_correction"]:
        raise C.ConfigError(
            "disp.direction_correction needs two-sided correlations. The files of correlations.folder are one-sided: "
            "they hold the average of both sides or one side only, without the noise from the opposite direction, and do "
            "not say which. Read two-sided files (b < 0) and run `swant cc` again, or set disp.direction_correction to "
            "false"
        )
    nsub = sum(_n_substacks(f) for f in day_files)
    # before the step: its last results stay (no day files: correlations read from files)
    if day_files and nsub < 3 and cfg["disp"]["max_jackknife_rel"] is not None:
        raise C.ConfigError(
            "%d sub-stacks: the jackknife needs at least 3; use shorter cc.substack_hours (and run "
            "swant cc again) or set disp.max_jackknife_rel to null" % nsub
        )
    with Step(cfg, "3_disp", ["data", "disp", "dispersion", "cores"]) as step, ExitStack() as cleanup:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        if shown and shown != stated:
            step.say(read_correlations.mismatch(stated, shown))
        freqs = measurement_band(cfg, step)
        period = by_period(freqs)
        step.say(
            "measurement frequencies: %d, %s, on the 1-2-5 grid of frequencies"
            % (len(freqs), told_band(freqs[0], freqs[-1], period))
        )
        with h5py.File(stack, "r") as h:
            cnt = h["count"][:]
            sta1, sta2 = [x.decode() for x in h["sta1"][:]], [x.decode() for x in h["sta2"][:]]
            coords = {k: h[k][:] for k in ("lon1", "lat1", "lon2", "lat2")}
            dist_all = h["dist_km"][:]
        known = set(sta1) | set(sta2) | set(imported_coords)
        if cfg["disp"]["exclude_pairs"]:
            folder = "2_cc" if cfg["correlations"]["folder"] else "1_clean"
            known.update(stations.read_csv(data_dir(cfg, folder, "stations_used.csv")))
            known.update(cfg["data"]["exclude_stations"])
            listed = set(stations.read_table(cfg["data"]["station_file"]))
            known.update(name for name in listed if "." in name or not any(n.split(".")[-1] == name for n in known))
        exclude_pairs = stations.excluded_pairs(cfg, known)
        measurement_stack = stack
        if exclude_pairs:
            omitted = np.array([tuple(sorted(pair)) in exclude_pairs for pair in zip(sta1, sta2)])
            step.say(
                "disp.exclude_pairs: %d pairs listed, %d with correlations omitted from measurement and F-J"
                % (len(exclude_pairs), np.count_nonzero(omitted & (cnt > 0)))
            )
            cnt[omitted] = 0
            if cross:
                cross_count[omitted] = 0
            if not cnt.any():
                raise C.ConfigError("no pairs with correlations left after disp.exclude_pairs")
            tmp = cleanup.enter_context(tempfile.TemporaryDirectory(dir=step.data))
            measurement_stack = selected_stack(stack, os.path.join(tmp, "stack.h5"), cnt)
        use = np.where(cnt > 0)[0]
        dist = dist_all[use]
        ref_use = np.flatnonzero(cross_count > 0) if cross else use
        ref_dist = dist_all[ref_use]
        if cross:
            if not ref_use.size:
                raise C.ConfigError("disp.fj_correlations: ZR-RZ has no pairs with count_cross > 0")
            nref = np.count_nonzero(ref_dist <= (cfg["disp"]["fj_max_distance_km"] or np.inf))
            step.say("ZR-RZ reference: %d pairs with cross-component data within disp.fj_max_distance_km" % nref)
            step.say("ZR-RZ follows retrograde Rayleigh-wave motion.")
            step.say(
                "WARNING: the fundamental mode can be prograde over a soft cover; do not use this reference there. Inspect figures/fj_reference.png."
            )
        for f in glob.glob(step.path("reference_input_*")) + glob.glob(step.path("higher_mode_input_*")):  # earlier run
            os.remove(f)
        if cfg["disp"]["reference"] != "fj":  # kept with the results: swant inv rewrites its vs_model.csv
            src = cfg["disp"]["reference_file"]
            shutil.copyfile(src, step.path("reference_input_" + os.path.basename(src)))
        if cfg["disp"]["higher_mode_model"]:
            src = cfg["disp"]["higher_mode_model"]
            shutil.copyfile(src, step.path("higher_mode_input_" + os.path.basename(src)))
        fj_path = step.path("fj.h5")
        fj_method = cfg["disp"]["fj_method"]
        c_scan = reference.scan_velocities(cfg["data"]["velocity_range_kms"])
        cached_fj = _reusable_fj(
            fj_path, stack, freqs, c_scan, cfg["disp"]["fj_max_distance_km"], fj_method, exclude_pairs, kind=kind
        )
        ground = topography.read(cfg["data"]["topography"]) if cfg["data"]["topography"] else None
        if ground and not ground.holds(*(np.r_[coords[k + "1"], coords[k + "2"]] for k in ("lon", "lat"))):
            raise C.ConfigError("data.topography does not reach all stations")
        need_spectra = cached_fj is None or reference.local_windows(cfg) or ground
        X = None
        if need_spectra:
            X = [fj.stack_spectra(stack, ref_use, freqs, analytic=(fj_method == "mfj"), key=key) for key in parts]
            if cross:
                X = 0.5 * (X[0] - X[1])
            else:
                X = np.stack(X, axis=-1) if cfg["data"]["wave"] == "love" else X[0]
        ref = reference.build(
            cfg, X, ref_dist, freqs, step.say, coords, n_cores, fj_image=cached_fj, use=ref_use, kind=kind
        )
        if ground:
            step.say("topography: smoothing the ground to the wavelength of every frequency")
            stretch_c, stretch_u = topography.stretches(ground, coords, freqs, ref["c"])
            if cfg["disp"]["reference"] == "fj":  # that one, with the distances on the map, gave the wavelengths
                ref = reference.build(
                    cfg,
                    X,
                    ref_dist,
                    freqs,
                    step.say,
                    coords,
                    n_cores,
                    use=ref_use,
                    stretch=stretch_c[ref_use],
                    kind=kind,
                )
            topography.report(step, freqs, stretch_c[use], ground.lengthening(ground.metric(0.0), coords)[use])
        local_line = "position_km" in ref.get("local", {})
        line_fj = cfg["data"]["array"] == "line" and cfg["disp"]["reference"] == "fj"
        if line_fj:
            spacing = station_spacing(coords)
            f_alias = reference.line_alias_frequency(freqs, ref["c"], spacing)
            if local_line:
                ref["local"]["alias_hz"] = np.nan if f_alias is None else f_alias
        reference.write_csv(step.path("reference.csv"), ref)
        st = os.stat(stack)
        md = cfg["disp"]["fj_max_distance_km"]
        with h5py.File(fj_path + ".tmp", "w") as h:
            h["freqs"], h["c"], h["image"], h["picks"] = freqs, ref["fj_c"], ref["fj_image"], ref["fj_picks"]
            write_local(h, ref.get("local", {}))
            h.attrs["guides"] = json.dumps(ref["fj_guides"], default=float)
            h.attrs["fj_format"] = FJ_FORMAT
            h.attrs["fj_method"] = fj_method
            h.attrs["fj_correlations"] = kind
            if exclude_pairs:
                h.attrs["exclude_pairs"] = json.dumps(sorted(exclude_pairs))
            h.attrs["stack_size"] = st.st_size
            h.attrs["stack_mtime"] = st.st_mtime_ns
            h.attrs["fj_max_distance_km"] = -1.0 if md is None else float(md)
            if ground:
                h.attrs["topography"] = cfg["data"]["topography"]
        os.replace(fj_path + ".tmp", fj_path)
        defined = np.isfinite(ref["c"])
        step.say(
            "reference: %s; defined at %d of %d frequencies, %s"
            % (ref["source"], defined.sum(), len(freqs), told_band(freqs[defined].min(), freqs[defined].max(), period))
        )
        if line_fj:
            if f_alias is not None:
                step.say(
                    "WARNING: stations %.3g km apart along the line: the F-J spectrum is spatially aliased above "
                    "c / (2 x spacing), from %s at the reference (Wang et al. 2019, eq. 14); picks above it can "
                    "follow an alias: limit disp.fj_band_hz below it, or give a reference (disp.reference)"
                    % (spacing, told(f_alias, period))
                )
        with step.figure("fj_reference"):  # before the measurement, which rests on it
            longest = float(dist.max()) / float(cfg["disp"]["min_wavelengths"])
            disp_figures.fj_reference(cfg, ref, longest, step.fig("fj_reference"), step.say)
        check_figures = "figures/fj_reference.png"
        if local_line:
            with step.figure("fj_reference_local"):
                disp_figures.local_line(cfg, ref, step.fig("fj_reference_local"), step.say)
            check_figures += " and figures/fj_reference_local.png"
        if cfg["disp"]["reference"] == "fj":
            note_rises(ref, step.say)
            ridge_check.report(ref, cfg["data"]["velocity_range_kms"], step.say)
            step.say(
                "CHECK %s: the reference must follow the fundamental-mode ridge (the slowest "
                "ridge at each frequency). If it does not, give one or a few points on that ridge (disp.fj_points), "
                "or limit the picks to where it does (disp.fj_band_hz), or give a model or a curve (disp.reference), "
                "and run `swant disp` again." % check_figures
            )
            if local_line and cfg["disp"]["fj_points"]:
                local = ref["local"]
                step.say(
                    "disp.fj_points constrain only the whole-array curve. Each local ridge starts from the whole-array "
                    "seed at %.6g Hz, %.6g km/s, and is traced upwards independently. If that starting point is on the "
                    "wrong ridge, raise the lower bound of disp.fj_band_hz to a frequency where the slow ridge is clear."
                    % (local["freqs"][0], local["array_c"][0])
                )
        else:
            step.say(
                "CHECK figures/fj_reference.png: the reference (%s) should follow the fundamental-mode ridge. Where the "
                "spectrum shows no ridge nothing here tests it, and a reference off by half a cycle puts the velocities on "
                "a wrong one. A model holds at the frequencies it was fitted to (4_inv/data/start_fit.csv): keep "
                "disp.fmin_hz and disp.fmax_hz within them." % ref["source"]
            )
        step.say("measuring %d pairs, %d with data (%d jackknife groups: the sub-stacks)" % (len(cnt), len(use), nsub))
        p = settings(cfg)
        if not day_files:
            step.say("correlations read from files, without sub-stacks: no errors of c and U, no jackknife criterion")
            p["max_jackknife_rel"] = None
        vel = [float(v) for v in cfg["data"]["velocity_range_kms"]][::-1]
        c_ref, u_ref = ref.get("pair_c", ref["c"]), ref.get("pair_u", ref["u"])
        # the pairs are measured with their distances on the map: with topography, against the velocities on the map
        c_map, u_map = (c_ref / stretch_c, u_ref / stretch_u) if ground else (c_ref, u_ref)
        m = disp_pairs.measure_all(measurement_stack, day_files, freqs, c_map, u_map, p, vel, n_cores, step.say)
        energy = None
        if p["direction_correction"]:
            step.say("bias of the phase velocities by the source direction, from the correlations")
            energy = noise_direction.correct(m, stack, coords, dist_all, freqs, c_map, u_map, p, n_cores, step.say)
        if ground:
            m.update(c=m["c"] * stretch_c, sigma=m["sigma"] * stretch_c, stretch_c=stretch_c)
            m.update(u=m["u"] * stretch_u, u_sigma=m["u_sigma"] * stretch_u, stretch_u=stretch_u)
        strength = None
        if p["higher_mode_model"]:
            step.say("bias of the phase velocities by the first higher mode, from the model and the correlations")
            strength = higher_mode.correct(
                m,
                stack,
                p["higher_mode_model"],
                coords,
                dist_all,
                freqs,
                c_ref,
                u_ref,
                p,
                n_cores,
                P.vp_vs(cfg),
                step.say,
            )["strength"]
        if p["tomographic_qc"]:
            step.say("phase travel-time quality control against smooth dispersion maps")
            disp_qc.reject_phase_outliers(m, coords, dist_all, freqs, p["min_points"], step.say)
        with h5py.File(step.path("measurements.h5.tmp"), "w") as h:
            for k, v in m.items():
                h[k] = v if k.startswith("reason") or k == "side" else v.astype(np.float32)
            h["freqs"], h["c_ref"], h["u_ref"] = freqs, c_ref, u_ref
            if energy is not None:
                h["noise_energy"], h["noise_azimuth_deg"] = energy, noise_direction.AZIMUTHS
            if strength is not None:
                h["mode_strength"] = strength
            h["sta1"], h["sta2"], h["dist_km"] = np.array(sta1, "S"), np.array(sta2, "S"), dist_all
            h.attrs.update(
                {
                    k: ("none" if v is None else json.dumps(v) if isinstance(v, (list, tuple)) else v)
                    for k, v in p.items()
                }
            )
            h.attrs["reasons"] = str(D.REASONS)
        os.replace(step.path("measurements.h5.tmp"), step.path("measurements.h5"))
        ok = D.accepted(m["reason"], m["c"])
        ok_u = D.accepted(m["reason_u"], m["u"])
        disp_pairs.sides_differ(m["side_gap"], ok, freqs, step.say, cfg["data"]["array"] == "line")
        change = against_previous(step.path("dispersion.csv"), ok, m["c"], freqs, sta1, sta2, dist_all)
        write_table(step.path("dispersion.csv"), ok, ok_u, m, freqs, sta1, sta2, coords, dist_all)
        med = write_medians(step.path("median_vs_reference.csv"), ok, ok_u, m, freqs, ref)
        write_rejections(step.path("rejections.csv"), ok, ok_u, m, freqs)
        check = reference_check.compare(freqs, c_ref, u_ref, m["c"], ok, m["u"], ok_u)
        reference_check.write_csv(step.path("reference_check.csv"), check)
        reference_check.report(check, p["reference_error"], step.say)
        reference_check.report_phase_scatter(c_ref, m["c"], ok, p["reference_error"], step.say)
        length = dist_all[:, None] * m.get("stretch_c", 1)
        reference_check.report_cycles(
            freqs, reference_check.cycles_off(freqs, c_ref, m["c"], ok, length), sta1, sta2, step.say
        )
        if not cfg["dispersion"]["file"]:  # else of the combined table, in read_dispersion.finish
            positions = np.c_[tuple(coords[k] for k in ("lon1", "lat1", "lon2", "lat2"))]
            checks = leg_check.table(freqs, positions, length, np.where(ok, m["c"], np.nan))
            leg_check.write_csv(step.path("two_leg_check.csv"), checks)
            leg_check.report(checks, step.say)
        counts = D.reason_counts(m["reason"][cnt > 0])
        counts_u = D.reason_counts(m["reason_u"][cnt > 0])
        step.say("rejected phase velocities (a value can have several reasons): %s" % _reasons(counts))
        step.say("rejected group velocities: %s" % _reasons(counts_u))
        step.number("pairs measured", int(len(use)))
        if p["branch"] == "stronger":
            n_pos, n_neg = int((m["side"][use] == 1).sum()), int((m["side"][use] == -1).sum())
            step.say("branch: stronger: positive lags for %d pairs, negative lags for %d" % (n_pos, n_neg))
            step.number("pairs measured on positive / negative lags", [n_pos, n_neg])
        step.number("pairs with a phase-velocity curve", int(ok.any(axis=1).sum()))
        step.number("accepted phase velocities", int(ok.sum()))
        step.number("pairs with a group-velocity curve", int(ok_u.any(axis=1).sum()))
        step.number("accepted group velocities", int(ok_u.sum()))
        step.number("rejections of c by reason", counts)
        step.number("rejections of U by reason", counts_u)
        if not ok.any():
            step.warning = nothing_accepted(counts, len(use), len(freqs), int(ok_u.sum()))
        if med is not None:
            step.number("median of (median c / reference - 1), %", round(med, 2))
        if change is not None:
            both, moved, new, gone = change
            step.say(
                "against the previous dispersion.csv: %d phase velocities in both, %d (%.2f %%) moved by more than half"
                " a cycle; %d new, %d no longer accepted" % (both, moved, 100 * moved / max(1, both), new, gone)
            )
            step.number("phase velocities moved by more than half a cycle since the previous run", moved)
        if cfg["dispersion"]["file"]:
            read_dispersion.finish(cfg, step, imported, imported_coords)
        step.draw()


def note_rises(ref, say):
    """A warning per band where the F-J reference rises with frequency by more than the velocity step of the image."""
    for band in reference.rising(ref["freqs"], ref["c"], ref["u"], float(np.diff(ref["fj_c"][:2])[0])):
        say(
            "WARNING: the reference phase velocity rises with frequency at %s (its group velocity, around "
            "which the group arrival is searched, is above the phase velocity there, or negative where the rise is "
            "steep, and then no arrival is searched for). Real curves rarely do; where the F-J ridge is not clear it "
            "is the smoothing following scattered picks: limit disp.fj_band_hz to the clear ridge and run "
            "`swant disp` again. Beyond the ridge no reference is known, and neither is the number of cycles."
            % told_band(*band, by_period(ref["freqs"]))
        )


def station_spacing(coords):
    """Median distance (km) from each station of the pairs (coords lon1 lat1 lon2 lat2) to its nearest neighbour."""
    from .geo import geodesic_km

    xy = np.unique(
        np.round(np.r_[np.c_[coords["lon1"], coords["lat1"]], np.c_[coords["lon2"], coords["lat2"]]], 7), axis=0
    )
    i, j = np.triu_indices(len(xy), 1)
    d = np.atleast_1d(geodesic_km(xy[i, 0], xy[i, 1], xy[j, 0], xy[j, 1])[0])
    near = np.full(len(xy), np.inf)
    np.minimum.at(near, i, d)
    np.minimum.at(near, j, d)
    return float(np.median(near))


def against_previous(path, ok, c, freqs, sta1, sta2, dist):
    """The accepted phase velocities against those of the dispersion.csv a previous run left in path -> (in both,
    moved by more than half a cycle, new, no longer accepted), or None without one.  Half a cycle: the phase travel
    time r / c changed by more than half a period, |r / c - r / c_prev| f > 1/2; when the reference is the 3-D model
    of the previous pass, the passes are repeated until few values move."""
    if not os.path.exists(path):
        return None
    with open(path, newline="") as fh:  # station names stay text (001 is not 1)
        old = {
            (r["sta1"], r["sta2"], round(float(r["frequency_hz"]), 4)): float(r["c_kms"])
            for r in csv.DictReader(fh)
            if r["c_kms"]  # empty: a row with only an accepted group velocity
        }
    both = moved = new = 0
    for q, k in zip(*np.where(ok)):
        v = old.pop((sta1[q], sta2[q], round(float(freqs[k]), 4)), None)
        if v is None:
            new += 1
            continue
        both += 1
        moved += abs(dist[q] / c[q, k] - dist[q] / v) * freqs[k] > 0.5
    return both, int(moved), new, len(old)


# the settings behind each reason that can reject every value (docs/files.md)
SETTINGS = {
    "no_reference": "disp.fj_band_hz",
    "path_short": "disp.min_wavelengths",
    "no_arrival": "disp.group_window",
    "snr": "disp.snr_min",
    "cycle_ambiguous": "disp.reference_error",
    "phase_slip": "disp.slip_cycles",
    "jackknife": "disp.max_jackknife_rel",
    "short_run": "disp.min_points",
    "tomographic_residual": "disp.tomographic_qc",
    "source_direction": "disp.direction_correction",
}


def nothing_accepted(counts, pairs, freqs, n_group):
    """The warning when no phase velocity was accepted: the three most frequent reasons, and what to look at."""
    top = sorted((k for k in SETTINGS if counts[k]), key=counts.get, reverse=True)[:3]
    return (
        "NO PHASE VELOCITY WAS ACCEPTED on any of the %d pairs (group velocities accepted: %d). Main reasons, of %d "
        "values (pairs x frequencies; a value can have several): %s. Look first at figures/fj_reference.png: if the "
        "reference is not on the fundamental-mode ridge, correct it (disp.fj_points, disp.fj_band_hz or "
        "disp.reference). If it is, data/rejections.csv shows which reason rejects which frequencies: the setting "
        "is named with each above, and more days of data raise the SNR. Then run `swant disp` again."
        % (
            pairs,
            n_group,
            pairs * freqs,
            ", ".join("%s %d (%s)" % (k.replace("_", " "), counts[k], SETTINGS[k]) for k in top),
        )
    )


def _reasons(counts):
    return ", ".join("%s %d" % (k.replace("_", " "), v) for k, v in counts.items() if v) or "none"


def _n_substacks(path):
    with h5py.File(path, "r") as h:
        return h["count"].shape[0]


def _f(x, fmt="%.5f"):
    return fmt % x if np.isfinite(x) else ""


def write_table(path, ok, ok_u, m, freqs, sta1, sta2, coords, dist):
    """One row per pair and frequency with an accepted c or U; a rejected one is left empty."""
    with open(path, "w") as fh:
        fh.write("sta1,sta2,lon1,lat1,lon2,lat2,dist_km,frequency_hz,period_s,c_kms,sigma_kms,u_kms,u_sigma_kms,snr")
        fh.write(",stretch_c,stretch_u\n" if "stretch_c" in m else "\n")
        for q, k in zip(*np.where(ok | ok_u)):
            c, sg = (m["c"][q, k], m["sigma"][q, k]) if ok[q, k] else (np.nan, np.nan)
            u, us = (m["u"][q, k], m["u_sigma"][q, k]) if ok_u[q, k] else (np.nan, np.nan)
            fh.write(
                "%s,%s,%.6f,%.6f,%.6f,%.6f,%.4f,%.6f,%.6f,%s,%s,%s,%s,%.2f"
                % (
                    sta1[q],
                    sta2[q],
                    coords["lon1"][q],
                    coords["lat1"][q],
                    coords["lon2"][q],
                    coords["lat2"][q],
                    dist[q],
                    freqs[k],
                    1 / freqs[k],
                    _f(c),
                    _f(sg),
                    _f(u),
                    _f(us),
                    m["snr"][q, k],
                )
            )
            fh.write(",%.6f,%.6f\n" % (m["stretch_c"][q, k], m["stretch_u"][q, k]) if "stretch_c" in m else "\n")


def write_rejections(path, ok, ok_u, m, freqs):
    """rejections.csv (see above): the shares of a velocity add up to 100 %."""
    with_data = ~(m["reason"] == D.REASONS["no_data"]).all(axis=1)
    names, shares = ["frequency_hz"], [freqs]
    for kind, key, good in (("phase", "reason", ok), ("group", "reason_u", ok_u)):
        reason, left = m[key][with_data], ~good[with_data]
        names.append(kind + "_accepted")
        shares.append(100 * good[with_data].mean(axis=0))
        for name, bit in D.REASONS.items():
            if name == "no_data":
                continue
            first = left & ((reason & bit) > 0)
            left &= ~first
            names.append("%s_%s" % (kind, name))
            shares.append(100 * first.mean(axis=0))
    np.savetxt(path, np.c_[tuple(shares)], fmt="%.4g", delimiter=",", header=",".join(names), comments="")


def write_medians(path, ok, ok_u, m, freqs, ref):
    """Per frequency the medians of the accepted c and U against the reference; -> median of the deviations of c (%)
    over the frequencies with at least 10 pairs (an offset of the order of a branch spacing, 2 x disp.reference_error,
    points to wrong cycle counts; a steady offset of a few percent is a real difference from the reference)."""
    devs = []
    with open(path, "w") as fh:
        fh.write(
            "frequency_hz,pairs_c,median_c_kms,c_ref_kms,deviation_c_percent,pairs_u,median_u_kms,u_ref_kms,"
            "deviation_u_percent\n"
        )
        for k, f in enumerate(freqs):
            row = ["%.6f" % f]
            for key, good, r in (("c", ok, ref["c"]), ("u", ok_u, ref["u"])):
                v = m[key][good[:, k], k]
                med = float(np.median(v)) if v.size else np.nan
                dev = 100 * (med / r[k] - 1) if v.size and np.isfinite(r[k]) else np.nan
                if key == "c" and v.size >= 10 and np.isfinite(dev):
                    devs.append(dev)
                row += ["%d" % v.size, reference._v(med), reference._v(r[k]), _f(dev, "%.2f")]
            fh.write(",".join(row) + "\n")
    return float(np.median(devs)) if devs else None
