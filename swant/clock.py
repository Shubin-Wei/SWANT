"""Check of station clock errors from ambient-noise cross-correlations (swant clock; after swant cc).

Sign convention:
  A clock error delta_t_i at station i shifts every correlation involving i by Delta_ij = delta_t_i - delta_t_j:
  the causal arrival (positive lag, energy travelling from station 1 to station 2) moves later by Delta_ij and
  the acausal arrival moves earlier in reversed lag by Delta_ij.
  Positive offset_s means timestamps are EARLY (clock slow); add offset_s to timestamps to correct them.
  A common shift of the whole array cannot be seen, so all results are relative to the array median.

The method combines two established approaches (both strictly read-only; no correlations are modified):
  1. Time-lapse shifts relative to an iteratively aligned reference correlation (RCF; Hable et al. 2018,
     Sec. 3.2-3.3 & 4.3, eqs. 2-5, Figs. 9-10): starting from the highest-count window, each window is shifted
     using vectorized FFT waveform cross-correlation (SNR >= 1.0, CC >= 0.85 * CC_av, CC^2 weights with Huber IRLS)
     and re-stacked for up to 3 iterations. Because the RCF shares the same directional illumination as each window,
     stationary uneven noise cancels out. The shortest resolvable error duration is window_days.
  2. Causal-acausal time symmetry on the aligned stack (Weemstra et al. 2021, Sec. 5-7, eqs. 5, 12-13, 16-17;
     Naranjo et al. 2024, OCloC, Sec. 2.2-2.6): pairs at least 1.5 wavelengths apart with two-sided SNR >= 5.0
     undergo a coarse waveform symmetry scan on the coarsest band with Huber IRLS (k = 1.345; Huber 1964), followed by
     iterative fine waveform symmetry from coarse to fine bands. An offset beyond max_offset_s (3 periods of the
     coarsest band within maxlag; half a period of the finest band where the coarse scan cannot tell its cycles apart),
     or of a station whose pairs disagree by more than a quarter period, is refused ("unmeasurable").
  3. Directional-noise guard: before trusting static offsets, beamforming contrast on the surface-wave slowness
     ring (swant.beam.bands_power; Ruigrok et al. 2017) is checked. When peak-to-median contrast >= 6.0 dB (4x power;
     or median branch amplitude ratio >= 6.0 dB for linear arrays), static offsets are left NaN and flagged as
     "uneven noise", while temporal drift/jump checks still run.

When no daily files are present (e.g. correlations read from external files), only step 2 (and step 3) runs on stack.h5.
Both Rayleigh (ZZ) and Love (TT, stored in ccf) two-sided correlations are supported.

Results in OUTPUT/5_clock/data (the figure in OUTPUT/5_clock/figures):
  clocks.csv    one row per station and time window: station, window, start_day, end_day, mid_day, offset_s,
                error_s, var_s, var_error_s, n_pairs (+ = timestamps early)
  stations.csv  one row per station: station, lon, lat, mean_offset_s, mean_error_s, max_abs_offset_s,
                drift_range_s, drift_start_day, drift_end_day, n_pairs, check
  bands.csv     the frequency bands used, window length, pass share, residual rms, quarter period, beam_db,
                and max_offset_s
"""

import os

import h5py
import numpy as np

from . import config as C
from . import resources
from .clock_measure import (
    COARSE_PERIODS,
    DIST_WL,
    RCF_CC_RATIO,
    SNR_RCF,
    SNR_SYM,
    UPSAMPLE_COARSE,
    UPSAMPLE_FINE,
    WINDOW_CANDIDATES,
    bandpass_ccf,
    choose_bands,
    choose_window_days,
    make_window_stack,
    max_measurable_offset,
    measure_coarse_symmetry,
    measure_rcf_shifts,
    measure_symmetry,
    partition_days,
    shift_ccf,
    window_count_sum,
)
from .clock_solve import (
    BEAM_DB,
    HUBER_K,
    LOCAL_SOURCE_RATIO,
    SIGMA_MULT,
    check_local_noise_source,
    check_noise_direction,
    invert_network,
    invert_network_robust,
    judge_stations,
)
from .step import Step, data_dir, need
from .steps import STEPS

FOLDER = STEPS["clock"].folder
RCF_MAX_ITER = 3
RCF_TOL_S = 0.01

__all__ = [
    "BEAM_DB",
    "COARSE_PERIODS",
    "DIST_WL",
    "FOLDER",
    "HUBER_K",
    "RCF_CC_RATIO",
    "SIGMA_MULT",
    "SNR_RCF",
    "SNR_SYM",
    "UPSAMPLE_COARSE",
    "UPSAMPLE_FINE",
    "WINDOW_CANDIDATES",
    "bandpass_ccf",
    "check_noise_direction",
    "choose_bands",
    "choose_window_days",
    "invert_network",
    "invert_network_robust",
    "iterative_symmetry",
    "max_measurable_offset",
    "measure_coarse_symmetry",
    "measure_rcf_shifts",
    "measure_symmetry",
    "partition_days",
    "run",
    "shift_ccf",
]


def _iter_windows(day_files, edges, npair, nlag):
    """Yield (k, cw, ws) one window at a time to bound peak memory usage."""
    for k, (d0, d1) in enumerate(edges):
        cw, ws = make_window_stack(day_files, d0, d1, npair, nlag)
        yield k, cw, ws


def _align_windows_rcf(
    day_files, edges, i_idx, j_idx, dist_km, n_sta, npair, nlag, fs, maxlag, fine_band, vel_range, n_cores
):
    """Iteratively align windows to a reference stack (Hable et al. 2018, Sec. 4.3, Figs. 9-10)."""
    n_win = len(edges)
    # Choose the window with highest total count as the initial unmixed RCF (reads count only)
    best_k = 0
    best_sum = -1.0
    for k, (d0, d1) in enumerate(edges):
        s = window_count_sum(day_files, d0, d1)
        if s > best_sum:
            best_sum = s
            best_k = k
    rcf, _ = make_window_stack(day_files, edges[best_k][0], edges[best_k][1], npair, nlag)

    var_s = np.full((n_win, n_sta), np.nan, dtype=np.float64)
    var_err = np.full((n_win, n_sta), np.nan, dtype=np.float64)
    prev_var = None

    for it in range(RCF_MAX_ITER):
        rcf_filt = bandpass_ccf(rcf, fs, fine_band[0], fine_band[1])
        m2_raw = []
        for _, cw, _ in _iter_windows(day_files, edges, npair, nlag):
            m2_raw.append(
                measure_rcf_shifts(
                    bandpass_ccf(cw, fs, fine_band[0], fine_band[1]),
                    rcf_filt,
                    dist_km,
                    fs,
                    maxlag,
                    fine_band[0],
                    fine_band[1],
                    vel_range,
                    n_cores=n_cores,
                )
            )
        cc_mat = np.array([m["cc"] for m in m2_raw])
        with np.errstate(invalid="ignore"):
            cc_av = np.nanmean(np.where(cc_mat > 0, cc_mat, np.nan), axis=0)
        var_s.fill(np.nan)
        var_err.fill(np.nan)
        for k, mr in enumerate(m2_raw):
            keep = mr["ok"] & np.isfinite(cc_av) & (mr["cc"] >= RCF_CC_RATIO * cc_av)
            inv = invert_network_robust(
                i_idx,
                j_idx,
                np.where(keep, mr["d"], np.nan),
                np.where(keep, mr["cc"] ** 2, np.nan),
                n_sta,
                factor=1.0,
            )
            var_s[k] = inv["tau"]
            var_err[k] = inv["sigma"]

        # Re-stack shifted windows into an updated RCF without keeping all windows in RAM
        aligned_num = np.zeros((npair, nlag), dtype=np.float64)
        aligned_w = np.zeros(npair, dtype=np.float64)
        measured = np.isfinite(var_s)
        for k, cw, ws in _iter_windows(day_files, edges, npair, nlag):
            dt_k = np.nan_to_num(var_s[k])
            usable = measured[k] | ~measured.any(axis=0)  # a window with an unknown shift would blur the stack
            ws = ws * (usable[i_idx] & usable[j_idx])
            shifted = shift_ccf(cw, fs, -(dt_k[i_idx] - dt_k[j_idx]))
            aligned_num += shifted * ws[:, None]
            aligned_w += ws
        rcf = np.zeros((npair, nlag), dtype=np.float64)
        nz = aligned_w > 0
        rcf[nz] = aligned_num[nz] / aligned_w[nz, None]

        if prev_var is not None:
            both = np.isfinite(var_s) & np.isfinite(prev_var)
            if both.any():
                # Compare after removing per-station mean offset (which tracks which RCF gauge was used)
                with np.errstate(invalid="ignore"):
                    dv_cur = var_s - np.nanmean(var_s, axis=0, keepdims=True)
                    dv_prv = prev_var - np.nanmean(prev_var, axis=0, keepdims=True)
                ok_d = np.isfinite(dv_cur) & np.isfinite(dv_prv)
                if ok_d.any() and float(np.max(np.abs(dv_cur[ok_d] - dv_prv[ok_d]))) < RCF_TOL_S:
                    break
        prev_var = var_s.copy()

    return rcf, var_s, var_err


def iterative_symmetry(ccf_raw, i_idx, j_idx, dist_km, n_sta, fs, maxlag, bands, vel_range, n_cores=1):
    """Stage 1: coarse coherence-weighted waveform symmetry on the coarsest band + Huber IRLS.
    Stage 2: iterative fine waveform symmetry from coarse to fine bands, starting from the coarse estimates where these
    tell the cycles of the fine band apart (median station residual below an eighth of its period: d = 2 (dt_i - dt_j)
    is searched within half a period), else from 0:
    then only errors below half that period can be told ("max_offset_s").
    """
    c_lo, c_hi = bands[0]
    tc0 = 1.0 / (0.5 * (c_lo + c_hi))
    f0 = bandpass_ccf(ccf_raw, fs, c_lo, c_hi)
    coarse_m = measure_coarse_symmetry(f0, dist_km, fs, maxlag, c_lo, c_hi, vel_range, n_cores=n_cores)
    coarse_inv = invert_network_robust(i_idx, j_idx, coarse_m["d"], dist_km, n_sta, factor=2.0)
    tau_c = coarse_inv["tau"]
    mr_c = coarse_inv["sta_med_res"]
    period = 2.0 / sum(bands[-1])
    reliable = np.isfinite(mr_c).any() and np.nanmedian(mr_c) < 0.125 * period
    use_coarse = np.isfinite(tau_c) & (mr_c < 0.5 * tc0) & (np.abs(tau_c) > 1.4826 * mr_c) & reliable
    tau_ap = np.where(use_coarse, tau_c, 0.0)

    last_m = None
    last_inv = None
    for b_idx, (f_lo, f_hi) in enumerate(bands):
        filt = f0 if b_idx == 0 else bandpass_ccf(ccf_raw, fs, f_lo, f_hi)
        up = UPSAMPLE_COARSE if b_idx < len(bands) - 1 else UPSAMPLE_FINE
        for _ in range(2):
            ap_pair = tau_ap[i_idx] - tau_ap[j_idx]
            last_m = measure_symmetry(
                filt, dist_km, fs, maxlag, f_lo, f_hi, vel_range, apriori=ap_pair, upsample=up, n_cores=n_cores
            )
            last_inv = invert_network_robust(i_idx, j_idx, last_m["d"], dist_km, n_sta, factor=2.0)
            tau_ap = np.where(np.isfinite(last_inv["tau"]), last_inv["tau"], tau_ap)

    bound = max_measurable_offset(dist_km, maxlag, c_lo, c_hi, vel_range) if reliable else 0.5 * period
    last_inv["max_offset_s"] = bound
    last_inv["within"] = np.isfinite(last_inv["tau"]) & (np.abs(last_inv["tau"]) <= bound)
    if reliable:
        last_inv["within"] &= np.isfinite(tau_c)
    return last_m, last_inv


def run(cfg):
    need(cfg, STEPS["cc"].folder)
    cc_data = data_dir(cfg, STEPS["cc"].folder)
    stack_path = os.path.join(cc_data, "stack.h5")
    with h5py.File(stack_path, "r") as h:
        if bool(h.attrs.get("one_sided", False)):
            raise C.ConfigError("swant clock requires two-sided correlations (positive and negative lags)")
        sta1 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta1"][:]])
        sta2 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta2"][:]])
        lon1, lat1 = h["lon1"][:].astype(np.float64), h["lat1"][:].astype(np.float64)
        lon2, lat2 = h["lon2"][:].astype(np.float64), h["lat2"][:].astype(np.float64)
        dist_km = h["dist_km"][:].astype(np.float64)
        fs = float(h.attrs["fs"])
        maxlag = float(h.attrs["maxlag"])
        fmin = float(h.attrs["fmin"])
        fmax = float(h.attrs["fmax"])
        stack_ccf = h["ccf"][:].astype(np.float64)
        day_names = [s.decode() if isinstance(s, bytes) else s for s in h["days"][:]] if "days" in h else []

    days_dir = os.path.join(cc_data, "days")
    day_files = [os.path.join(days_dir, name) for name in day_names if os.path.exists(os.path.join(days_dir, name))]
    stations = np.array(sorted(set(sta1) | set(sta2)))
    sta_to_idx = {s: k for k, s in enumerate(stations)}
    n_sta = len(stations)
    i_idx = np.array([sta_to_idx[s] for s in sta1], dtype=int)
    j_idx = np.array([sta_to_idx[s] for s in sta2], dtype=int)
    lon = np.zeros(n_sta, dtype=np.float64)
    lat = np.zeros(n_sta, dtype=np.float64)
    for q in range(len(i_idx)):
        lon[i_idx[q]], lat[i_idx[q]] = lon1[q], lat1[q]
        lon[j_idx[q]], lat[j_idx[q]] = lon2[q], lat2[q]

    vel_range = (float(cfg["data"]["velocity_range_kms"][0]), float(cfg["data"]["velocity_range_kms"][1]))
    array_type = str(cfg["data"].get("array", "areal"))
    wave = str(cfg["data"].get("wave", "rayleigh"))
    npair, nlag = stack_ccf.shape
    f_hi_data = min(fmax, 0.4 * fs)
    quarter_period_s = 1.0 / (4.0 * f_hi_data)

    with Step(cfg, FOLDER, ["data", "cc", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        resources.limit_threads(n_cores)
        step.say("cores: %d (%s)" % (n_cores, how))
        step.say("sign convention: positive offset_s = timestamps early (clock slow; add offset_s to timestamps)")

        bands = choose_bands(stack_ccf, dist_km, fs, maxlag, fmin, fmax, vel_range)
        fine_band = bands[-1]
        step.derive("bands_hz", [[float("%.3g" % a), float("%.3g" % b)] for a, b in bands], "two-sided SNR")
        step.derive("quarter_period_s", round(quarter_period_s, 4), "1 / (4 * fmax)")

        if len(day_files) >= 2:
            win_days = choose_window_days(day_files, dist_km, fs, maxlag, npair, nlag, fine_band, vel_range)
            edges = partition_days(len(day_files), win_days)
        else:
            win_days = max(1, len(day_files))
            edges = [(0, max(1, len(day_files)))]
        n_win = len(edges)
        step.derive("window_days", int(win_days), "smallest window with median eligible two-sided SNR >= 5")

        if n_win >= 2:
            step.say("aligning %d time windows (%d days each) via iterative RCF" % (n_win, win_days))
            aligned, var_s, var_err = _align_windows_rcf(
                day_files, edges, i_idx, j_idx, dist_km, n_sta, npair, nlag, fs, maxlag, fine_band, vel_range, n_cores
            )
            win_labels = [
                (
                    os.path.splitext(os.path.basename(day_files[d0]))[0],
                    os.path.splitext(os.path.basename(day_files[d1 - 1]))[0],
                    0.5 * (d0 + d1 - 1) + 1.0,
                )
                for d0, d1 in edges
            ]
        else:
            step.say("no daily correlation files for multiple windows: checking the static stack offset only")
            aligned = stack_ccf
            var_s = np.zeros((1, n_sta), dtype=np.float64)
            var_err = np.zeros((1, n_sta), dtype=np.float64)
            win_labels = [("all", "all", 1.0)]

        # Directional-noise check on the unshifted full stack
        stack_filt = bandpass_ccf(stack_ccf, fs, fine_band[0], fine_band[1])
        beam_db, uneven_noise = check_noise_direction(
            stack_path, stack_filt, dist_km, fs, maxlag, fine_band, vel_range, array_type=array_type
        )
        step.derive("beam_db", round(beam_db, 2), "surface-wave slowness ring peak-to-median contrast (limit 6 dB)")
        local_source = False
        if uneven_noise:
            step.say(
                "WARNING: directional noise contrast %.1f dB >= %.1f dB; static clock offsets are suppressed "
                "(marked uneven noise), checking temporal drift/jump only" % (beam_db, BEAM_DB)
            )
        elif array_type != "line" and wave == "rayleigh":
            ratio, local_source = check_local_noise_source(
                aligned, lon, lat, i_idx, j_idx, dist_km, fs, fmin, fmax, fine_band, vel_range, n_cores=n_cores
            )
            step.derive(
                "local_source_ratio",
                round(ratio, 2),
                "best source inside or beside the array over best plane wave (limit %.0f)" % LOCAL_SOURCE_RATIO,
            )
            if local_source:
                step.say(
                    "WARNING: noise source inside or beside the array (ratio %.1f > %.1f); static clock offsets are "
                    "unmeasurable, checking temporal drift/jump only" % (ratio, LOCAL_SOURCE_RATIO)
                )

        if uneven_noise or local_source:
            mean_tau = np.full(n_sta, np.nan, dtype=np.float64)
            mean_err = np.full(n_sta, np.nan, dtype=np.float64)
            fine_med_res = None
            within = None
            max_off_s = float("nan")
            n_used = np.zeros(n_sta, dtype=int)
            pass_share = float("nan")
            rms_res = float("nan")
            offset = np.full((n_win, n_sta), np.nan, dtype=np.float64)
            error = np.full((n_win, n_sta), np.nan, dtype=np.float64)
        else:
            sym_m, sym_inv = iterative_symmetry(
                aligned, i_idx, j_idx, dist_km, n_sta, fs, maxlag, bands, vel_range, n_cores=n_cores
            )
            mean_tau = sym_inv["tau"]
            mean_err = sym_inv["sigma"]
            fine_med_res = sym_inv["sta_med_res"]
            within = sym_inv["within"]
            max_off_s = sym_inv["max_offset_s"]
            step.derive(
                "max_offset_s", round(max_off_s, 2), "3 periods of the coarse band within maxlag, or half of the fine"
            )
            n_used = sym_inv["n_used"]
            pass_share = float(sym_m["pass_share"])
            rms_res = float(sym_inv["rms_res"])
            if n_win >= 2:
                # the aligned stack is at the clock of the reference: its offset plus the shift of each window
                offset = mean_tau[None, :] + var_s
                error = np.hypot(mean_err[None, :], var_err)
                some = np.isfinite(offset).any(axis=0)
                mean_tau[some] = np.nanmean(offset[:, some], axis=0)
            else:
                offset = mean_tau[None, :]
                error = mean_err[None, :]

        check, max_abs, drift, idx_min, idx_max = judge_stations(
            mean_tau,
            offset,
            error,
            var_s,
            var_err,
            quarter_period_s,
            fine_med_res=fine_med_res,
            within=within,
            uneven_noise=uneven_noise,
        )
        # Mask static offsets for unmeasurable stations as well
        for s in range(n_sta):
            if check[s] == "unmeasurable":
                mean_tau[s] = np.nan
                mean_err[s] = np.nan
                offset[:, s] = np.nan
                error[:, s] = np.nan

        with open(step.path("clocks.csv"), "w") as fh:
            fh.write("station,window,start_day,end_day,mid_day,offset_s,error_s,var_s,var_error_s,n_pairs\n")
            for k, (sd, ed, md) in enumerate(win_labels):
                for s in range(n_sta):
                    fh.write(
                        "%s,%d,%s,%s,%.2f,%.4f,%.4f,%.4f,%.4f,%d\n"
                        % (
                            stations[s],
                            k + 1,
                            sd,
                            ed,
                            md,
                            offset[k, s],
                            error[k, s],
                            var_s[k, s],
                            var_err[k, s],
                            int(n_used[s]),
                        )
                    )

        with open(step.path("stations.csv"), "w") as fh:
            fh.write(
                "station,lon,lat,mean_offset_s,mean_error_s,max_abs_offset_s,drift_range_s,"
                "drift_start_day,drift_end_day,n_pairs,check\n"
            )
            for s in range(n_sta):
                d_sd = win_labels[idx_min[s]][0] if np.isfinite(drift[s]) else ""
                d_ed = win_labels[idx_max[s]][1] if np.isfinite(drift[s]) else ""
                fh.write(
                    "%s,%.6f,%.6f,%.4f,%.4f,%.4f,%.4f,%s,%s,%d,%s\n"
                    % (
                        stations[s],
                        lon[s],
                        lat[s],
                        mean_tau[s],
                        mean_err[s],
                        max_abs[s],
                        drift[s],
                        d_sd,
                        d_ed,
                        int(n_used[s]),
                        check[s],
                    )
                )

        with open(step.path("bands.csv"), "w") as fh:
            fh.write(
                "fmin_hz,fmax_hz,window_days,n_windows,pass_share,rms_res_s,quarter_period_s,beam_db,max_offset_s\n"
            )
            for a, b in bands:
                fh.write(
                    "%.4g,%.4g,%d,%d,%.4f,%.4f,%.4f,%.2f,%.2f\n"
                    % (a, b, win_days, n_win, pass_share, rms_res, quarter_period_s, beam_db, max_off_s)
                )

        step.say(
            "common array shift is unobservable; beam contrast %.1f dB, fixed offsets up to %s s can be told, "
            "shortest resolvable duration %d d, symmetry pass share %s, residual rms %s s, quarter period %.3f s"
            % (
                beam_db,
                ("%.1f" % max_off_s) if np.isfinite(max_off_s) else "n/a",
                win_days,
                ("%.0f %%" % (100.0 * pass_share)) if np.isfinite(pass_share) else "n/a",
                ("%.3f" % rms_res) if np.isfinite(rms_res) else "n/a",
                quarter_period_s,
            )
        )
        for what in np.unique(check[check != ""]):
            items = []
            for s in np.flatnonzero(check == what):
                if what == "drift/jump":
                    items.append(
                        "%s (range %.2f s, %s to %s)"
                        % (stations[s], drift[s], win_labels[idx_min[s]][0], win_labels[idx_max[s]][1])
                    )
                elif what == "offset":
                    items.append("%s (%+.2f s)" % (stations[s], mean_tau[s]))
                else:
                    items.append(stations[s])
            step.say("WARNING: %s: %s" % (what, ", ".join(items)))

        step.number("stations", n_sta)
        step.number("windows", n_win)
        step.number("stations that need a look", int((check != "").sum()))
        step.draw()
