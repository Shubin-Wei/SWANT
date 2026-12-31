"""Station-day similarity check (run at the end of swant cc; strictly read-only).

For every station and day, computes the median zero-lag normalized waveform similarity (cosine similarity,
as in SeisMIC compute_wfc / Steinmann et al. 2021) between that day's correlation and the leave-one-day-out
stack S_{-d}, over a data-derived surface-wave frequency band and two-sided velocity window.

Results in OUTPUT/2_cc/data/station_days.csv:
  station,day,similarity,n_pairs

No station or day is excluded automatically, and no pass/fail threshold is invented: the log lists the lowest
station-days and lowest whole-deployment stations for inspection only.
"""

import json
import math
import os
from array import array
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from time import monotonic

import h5py
import numpy as np
from numba import njit
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.signal import butter, sosfreqz

from . import resources
from .clock_measure import DIST_WL, bandpass_ccf, branch_snrs

MAX_BAND_SAMPLE = 400
PAIR_CHUNK = 4096  # pairs held in memory at a time
CHUNK_SAMPLES = 5_000_000  # also bound the work arrays for long lag windows
BAND_SNR = 10.0  # Bensen et al. (2007): SNR >= 10 for selecting a reliable surface-wave band
LOW_DAYS_SHOWN = 10
LOW_STATIONS_SHOWN = 5
LOW_DAYS_ARRAY_SHOWN = 5


def choose_band(stack_ccf, dist_km, cnt, fs, maxlag, fmin, fmax, vel_range):
    """Select an octave sub-band maximizing the count of eligible pairs with max(SNR+, SNR-) >= 10."""
    f_lo_all = float(fmin)
    f_top = min(float(fmax), 0.4 * float(fs))
    if f_top <= f_lo_all:
        f_top = min(float(fmax), 0.49 * float(fs))
    if f_top / f_lo_all >= 2.0:
        starts = np.geomspace(f_lo_all, 0.5 * f_top, 7)
        candidates = [(float(f0), float(2.0 * f0)) for f0 in starts]
    else:
        candidates = [(f_lo_all, f_top)]

    active = np.flatnonzero(cnt > 0)
    if active.size == 0:
        return candidates[0]
    if active.size > MAX_BAND_SAMPLE:
        sel = active[np.linspace(0, active.size - 1, MAX_BAND_SAMPLE, dtype=int)]
    else:
        sel = active
    sub_ccf = np.asarray(stack_ccf[sel], dtype=np.float64)
    sub_d = np.asarray(dist_km[sel], dtype=np.float64)

    best_score = (-1, -1.0)
    best_band = candidates[0]
    for f0, f1 in candidates:
        filt = bandpass_ccf(sub_ccf, fs, f0, f1)
        sp, sn, elig = branch_snrs(filt, sub_d, fs, maxlag, f0, f1, vel_range)
        if not elig.any():
            continue
        s_best = np.maximum(sp, sn)
        n_ok = int(np.sum(elig & (s_best >= BAND_SNR)))
        med = float(np.median(s_best[elig]))
        score = (n_ok, med)
        if score > best_score:
            best_score = score
            best_band = (f0, f1)
    return best_band


def pair_windows(dist_km, maxlag, band, vel_range):
    """Return eligible boolean mask and per-pair two-sided surface-wave lag bounds (t1, t2)."""
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    v_ref = 0.5 * (v_slow + v_fast)
    fc = math.sqrt(float(band[0]) * float(band[1]))
    tc = 1.0 / fc
    d = np.asarray(dist_km, dtype=np.float64)
    elig = (d >= DIST_WL * (v_ref / fc)) & (d / v_fast < 0.9 * maxlag)
    if not elig.any():
        elig = (d > 0.0) & (d / v_fast < 0.9 * maxlag)
    t1 = np.maximum(0.5 * tc, d / v_fast - 0.5 * tc)
    t2 = np.minimum(float(maxlag), np.maximum(d / v_slow + 0.5 * tc, t1 + 2.0 * tc))
    return elig, t1, t2


def _make_filter(nlag, fs, f_lo, f_hi, notches=()):
    """Precompute 5 % edge taper, fast FFT length and combined zero-phase notch x Butterworth bandpass response."""
    tl = max(2, int(0.05 * nlag))
    taper = np.ones(nlag, dtype=np.float64)
    ramp = 0.5 * (1.0 - np.cos(np.pi * np.arange(tl) / tl))
    taper[:tl] = ramp
    taper[-tl:] = ramp[::-1]

    nfft = next_fast_len(nlag)
    freqs = rfftfreq(nfft, d=1.0 / fs)
    sos = butter(4, [f_lo, f_hi], btype="bandpass", fs=fs, output="sos")
    _, h = sosfreqz(sos, worN=2.0 * np.pi * freqs / fs)
    resp = np.abs(h) ** 2
    if notches:
        wn = np.ones(freqs.size, dtype=np.float64)
        for fc, hw in notches:
            d = np.abs(freqs - float(fc))
            hw = float(hw)
            wn = np.where(d <= hw, 0.0, wn)
            trans = (d > hw) & (d < 1.5 * hw)
            wn = np.where(trans, wn * 0.5 * (1.0 - np.cos(np.pi * (d - hw) / (0.5 * hw))), wn)
        resp = resp * wn
    return taper, resp, nfft


def _filter_fft(arr, taper, resp, nfft, n_cores=1):
    """Apply precomputed zero-phase response via a single multi-threaded FFT pass."""
    if arr.shape[0] == 0:
        return np.empty((0, arr.shape[1]), dtype=np.float64)
    nlag = arr.shape[-1]
    x = np.empty((len(arr), nfft), dtype=np.float64)
    np.multiply(arr, taper, out=x[:, :nlag])
    x[:, nlag:] = 0.0
    spectrum = rfft(x, axis=-1, workers=n_cores)
    spectrum *= resp
    return irfft(spectrum, n=nfft, axis=-1, workers=n_cores)[:, :nlag]


def _read_rows(dataset, rows, axis):
    """Use a hyperslab for dense selections, avoiding HDF5's point-by-point selection overhead."""
    lo, hi = int(rows[0]), int(rows[-1]) + 1
    selection = [slice(None)] * dataset.ndim
    if hi - lo <= 1.25 * len(rows):
        selection[axis] = slice(lo, hi)
        values = dataset[tuple(selection)]
        return values if hi - lo == len(rows) else np.take(values, rows - lo, axis=axis)
    selection[axis] = rows
    return dataset[tuple(selection)]


@njit(cache=True, nogil=True)
def _similarities(day, total, locs, windows):
    """Cosines of the day and its leave-one-day-out reference inside each pair's lag window."""
    out = np.full(len(day), np.nan)
    for i, loc in enumerate(locs):
        num = yy = rr = 0.0
        for j in range(day.shape[1]):
            y = day[i, j] * windows[loc, j]
            r = (total[loc, j] - day[i, j]) * windows[loc, j]
            num += y * r
            yy += y * y
            rr += r * r
        den = np.sqrt(yy * rr)
        if den > 1e-30:
            out[i] = num / den
    return out


def _similarities_numpy(day, total, locs, windows):
    """The same cosines in NumPy, avoiding JIT compilation for a small check."""
    mask = windows[locs]
    y = day * mask
    r = (total[locs] - day) * mask
    num = np.sum(y * r, axis=1)
    den = np.sqrt(np.sum(y * y, axis=1) * np.sum(r * r, axis=1))
    return np.where(den > 1e-30, num / np.maximum(den, 1e-30), np.nan)


def compute(stack_path, day_files, vel_range, n_cores=1, log=None):
    """Compute per-(station, day) median zero-lag cosine similarity against the leave-one-day-out stack."""
    day_files = sorted(day_files)
    if len(day_files) < 2:
        return {
            "rows": [],
            "band": None,
            "dist_range_km": None,
            "n_elig_pairs": 0,
            "station_summary": [],
            "overall": {},
            "skipped_reason": "needs at least 2 days",
        }

    with h5py.File(stack_path, "r") as h:
        fs = float(h.attrs["fs"])
        fmin = float(h.attrs["fmin"])
        fmax = float(h.attrs["fmax"])
        maxlag = float(h.attrs["maxlag"])
        notches_raw = h.attrs.get("notches_hz", "[]")
        if isinstance(notches_raw, bytes):
            notches_raw = notches_raw.decode()
        notches = [(float(a), float(b)) for a, b in json.loads(notches_raw)]
        dist_km = h["dist_km"][:].astype(np.float64)
        cnt = h["count"][:].astype(np.float64)
        sta1 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta1"][:]])
        sta2 = np.array([s.decode() if isinstance(s, bytes) else s for s in h["sta2"][:]])
        has_weights = "weights" in h
        weights_all = h["weights"][:].astype(np.float64) if has_weights else None
        w_tot = weights_all.sum(axis=0) if has_weights else cnt.copy()
        nlag = h["ccf"].shape[1]
        band = choose_band(h["ccf"], dist_km, cnt, fs, maxlag, fmin, fmax, vel_range)

        f_lo, f_hi = float(band[0]), float(band[1])
        elig, t1_all, t2_all = pair_windows(dist_km, maxlag, band, vel_range)
        sel = np.flatnonzero(elig & (w_tot > 0))
        if sel.size == 0:
            return {
                "rows": [],
                "band": band,
                "dist_range_km": None,
                "n_elig_pairs": 0,
                "station_summary": [],
                "overall": {},
                "skipped_reason": "no eligible pairs with data",
            }

        lags = np.linspace(-maxlag, maxlag, nlag)
        t_keep = min(maxlag, float(np.max(t2_all[sel])) + 1.0 / f_lo)
        keep = np.flatnonzero(np.abs(lags) <= t_keep)
        lag_slice = slice(keep[0], keep[-1] + 1) if keep.size else slice(0, 0)
        lags_s = lags[lag_slice]

        # Combined zero-phase notch x Butterworth bandpass response (applied in one FFT pass per chunk).
        taper_tot, resp_tot, nfft = _make_filter(nlag, fs, f_lo, f_hi, notches=())
        taper_day, resp_day, _ = _make_filter(nlag, fs, f_lo, f_hi, notches=notches)

        day_names = [os.path.basename(f)[:-3] for f in day_files]
        day_meta = []
        by_sta_all = []
        s0 = 0
        for f in day_files:
            with h5py.File(f, "r") as hd:
                gp = hd["pair"][:]
                day_stas = [s.decode() if isinstance(s, bytes) else s for s in hd["stations"][:]]
                nsub = hd["count"].shape[0]
            day_meta.append((f, gp, s0, nsub))
            by_sta_all.append({s: array("d") for s in day_stas})
            s0 += nsub

        # Filter several days independently while keeping the total number of
        # lag samples in flight bounded. Each FFT uses a single thread here.
        small_check = sel.size * nlag * len(day_files) <= 4 * CHUNK_SAMPLES
        workers = 1 if small_check else min(n_cores, len(day_files))
        largest_day = max(nsub for _, _, _, nsub in day_meta)
        chunk = min(PAIR_CHUNK, max(1, CHUNK_SAMPLES // (nlag * workers * max(1, largest_day))))
        if small_check:
            chunk = PAIR_CHUNK
        similarity = _similarities_numpy if small_check else _similarities
        show_progress = log is not None and not small_check
        if show_progress:
            n_chunks = math.ceil(sel.size / chunk)
            every = math.ceil(n_chunks / 9)
            started = monotonic()
            log("station-day similarity: checking %d pairs across %d days" % (sel.size, len(day_files)))
        with ThreadPoolExecutor(max_workers=workers) if workers > 1 else nullcontext() as executor:
            for c0 in range(0, sel.size, chunk):
                sel_c = sel[c0 : c0 + chunk]
                c_lo, c_hi = int(sel_c[0]), int(sel_c[-1]) + 1
                raw_c = _read_rows(h["ccf"], sel_c, 0)
                filt_T_c = _filter_fft(w_tot[sel_c, None] * raw_c, taper_tot, resp_tot, nfft, n_cores=n_cores)[
                    :, lag_slice
                ]
                del raw_c
                win_masks_c = (np.abs(lags_s)[None, :] >= t1_all[sel_c, None]) & (
                    np.abs(lags_s)[None, :] <= t2_all[sel_c, None]
                )
                loc_in_chunk = np.full(c_hi - c_lo, -1, dtype=np.int64)
                loc_in_chunk[sel_c - c_lo] = np.arange(sel_c.size, dtype=np.int64)

                def day_similarity(meta):
                    f, gp, s_off, nsub = meta
                    cols = np.flatnonzero((gp >= c_lo) & (gp < c_hi))
                    cols = cols[loc_in_chunk[gp[cols] - c_lo] >= 0]
                    if cols.size == 0:
                        return (), ()
                    gp_k = gp[cols]
                    loc_k = loc_in_chunk[gp_k - c_lo]
                    with h5py.File(f, "r") as hd:
                        ccf_k = _read_rows(hd["ccf"], cols, 1)
                        cnt_k = _read_rows(hd["count"], cols, 1).astype(np.float64)
                    w_sub = weights_all[s_off : s_off + nsub, gp_k] if has_weights else cnt_k
                    w_d = w_sub.sum(axis=0)
                    if nsub == 1:
                        y_d = ccf_k[0] * w_sub[0, :, None]
                    else:
                        y_d = np.einsum("sp,spl->pl", w_sub, ccf_k.astype(np.float64))
                    del ccf_k
                    act = (w_d > 0) & ((w_tot[gp_k] - w_d) > 1e-6 * w_tot[gp_k])
                    if not act.any():
                        return (), ()
                    gp_a = gp_k[act]
                    loc_a = loc_k[act]
                    fft_cores = n_cores if executor is None else 1
                    filt_y = _filter_fft(y_d[act], taper_day, resp_day, nfft, n_cores=fft_cores)[:, lag_slice]
                    return gp_a, similarity(filt_y, filt_T_c, loc_a, win_masks_c)

                results = map(day_similarity, day_meta) if executor is None else executor.map(day_similarity, day_meta)
                for by_sta, (gp_a, sims) in zip(by_sta_all, results):
                    for q_glob, val in zip(gp_a, sims):
                        if not np.isfinite(val):
                            continue
                        a, b = sta1[q_glob], sta2[q_glob]
                        if a in by_sta:
                            by_sta[a].append(val)
                        if b in by_sta:
                            by_sta[b].append(val)
                if show_progress:
                    done = c0 + sel_c.size
                    if (c0 // chunk + 1) % every == 0 or done == sel.size:
                        elapsed = monotonic() - started
                        log(
                            "  station-day similarity: %d / %d pairs, elapsed %.1f s, estimated remaining %s"
                            % (done, sel.size, elapsed, resources.remaining_time(elapsed, done, sel.size))
                        )

    rows = []
    per_station = {}
    for day, by_sta in zip(day_names, by_sta_all):
        for s in sorted(by_sta):
            vals = by_sta[s]
            if vals:
                m = float(np.median(vals))
                rows.append((s, day, m, len(vals)))
                per_station.setdefault(s, []).append(m)
            else:
                rows.append((s, day, float("nan"), 0))

    rows.sort(key=lambda r: (r[0], r[1]))
    finite = np.array([r[2] for r in rows if np.isfinite(r[2])], dtype=np.float64)
    overall = {}
    if finite.size:
        overall = {
            "median": float(np.median(finite)),
            "p5": float(np.percentile(finite, 5)),
            "min": float(np.min(finite)),
            "max": float(np.max(finite)),
            "n_station_days": int(finite.size),
        }
    station_summary = []
    for s in sorted(per_station):
        arr = np.array(per_station[s], dtype=np.float64)
        station_summary.append((s, float(np.median(arr)), float(np.min(arr)), int(arr.size)))
    station_summary.sort(key=lambda r: r[1])

    return {
        "rows": rows,
        "band": band,
        "dist_range_km": (float(np.min(dist_km[sel])), float(np.max(dist_km[sel]))),
        "n_elig_pairs": int(sel.size),
        "station_summary": station_summary,
        "overall": overall,
        "skipped_reason": None,
    }


def write_csv(path, rows):
    with open(path + ".tmp", "w") as fh:
        fh.write("station,day,similarity,n_pairs\n")
        for s, day, sim, n in rows:
            if np.isfinite(sim):
                fh.write(f"{s},{day},{sim:.6f},{int(n)}\n")
            else:
                fh.write(f"{s},{day},nan,{int(n)}\n")
    os.replace(path + ".tmp", path)


def run(cfg, step, day_files, n_cores=1):
    """Run the read-only station-day similarity check, write station_days.csv and report the lowest entries."""
    res = compute(step.path("stack.h5"), day_files, cfg["data"]["velocity_range_kms"], n_cores=n_cores, log=step.say)
    write_csv(step.path("station_days.csv"), res["rows"])
    if res["skipped_reason"] is not None:
        step.say(f"station-day similarity skipped: {res['skipped_reason']}")
        return res

    f_lo, f_hi = res["band"]
    step.derive(
        "station_day_band_hz",
        [round(f_lo, 4), round(f_hi, 4)],
        "octave band with most eligible pairs at SNR >= 10",
    )
    ov = res["overall"]
    if not ov:
        step.say("station-day similarity skipped: no eligible pair has data on more than one day")
        return res
    d0, d1 = res["dist_range_km"]
    step.say(
        "station-day similarity (%s-%.3g Hz, %d pairs %.2f-%.2f km, leave-one-day-out cosine): "
        "median %.3f, p5 %.3f, min %.3f (%d station-days)"
        % (
            f"{f_lo:.3g}",
            f_hi,
            res["n_elig_pairs"],
            d0,
            d1,
            ov["median"],
            ov["p5"],
            ov["min"],
            ov["n_station_days"],
        )
    )
    finite_rows = [r for r in res["rows"] if np.isfinite(r[2])]
    lowest_days = sorted(finite_rows, key=lambda r: r[2])[:LOW_DAYS_SHOWN]
    if lowest_days:
        items = ", ".join(f"{s} ({day}: {sim:.3f}, n={n})" for s, day, sim, n in lowest_days)
        step.say(f"lowest station-days ({len(lowest_days)} of {len(finite_rows)}, all in station_days.csv): {items}")
    by_day = {}
    for _, day, sim, _ in finite_rows:
        by_day.setdefault(day, []).append(sim)
    lowest = sorted((float(np.median(v)), day, len(v)) for day, v in by_day.items())[:LOW_DAYS_ARRAY_SHOWN]
    items = ", ".join(f"{day} (median {med:.3f}, {n} stations)" for med, day, n in lowest)
    step.say(f"lowest days of the whole array (different noise, or few stations in place): {items}")
    lowest_stas = res["station_summary"][:LOW_STATIONS_SHOWN]
    if lowest_stas:
        items = ", ".join(f"{s} (median {med:.3f}, min {mn:.3f}, {nd} d)" for s, med, mn, nd in lowest_stas)
        step.say(f"lowest stations over all days: {items}")
    step.say(
        "station-day similarity is for inspection only (no station or day is excluded); low values can come from a "
        "moved station, sensor dropout or self-noise, a clock error (check with swant clock), or changing local noise "
        "— see 2_cc/data/station_days.csv"
    )
    return res
