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
from contextlib import ExitStack

import h5py
import numpy as np
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.signal import butter, sosfreqz

from .clock_measure import DIST_WL, bandpass_ccf, branch_snrs

MAX_BAND_SAMPLE = 400
PAIR_CHUNK = 4096
MAX_OPEN_DAYS = 128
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
    x = np.asarray(arr, dtype=np.float64) * taper
    nlag = x.shape[-1]
    return irfft(rfft(x, n=nfft, axis=-1, workers=n_cores) * resp, n=nfft, axis=-1, workers=n_cores)[:, :nlag]


def compute(stack_path, day_files, vel_range, n_cores=1):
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
        lag_mask = np.abs(lags) <= t_keep
        lags_s = lags[lag_mask]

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
            gp_sorted = bool(gp.size <= 1 or np.all(gp[1:] >= gp[:-1]))
            day_meta.append((f, gp, gp_sorted, s0, nsub, day_stas))
            by_sta_all.append({s: [] for s in day_stas})
            s0 += nsub

        with ExitStack() as stack_ctx:
            handles = (
                [stack_ctx.enter_context(h5py.File(f, "r")) for f in day_files]
                if len(day_files) <= MAX_OPEN_DAYS
                else None
            )
            for c0 in range(0, sel.size, PAIR_CHUNK):
                sel_c = sel[c0 : c0 + PAIR_CHUNK]
                c_lo, c_hi = int(sel_c[0]), int(sel_c[-1]) + 1
                is_contig_sel = (c_hi - c_lo) == sel_c.size
                raw_c = h["ccf"][c_lo:c_hi] if is_contig_sel else h["ccf"][sel_c]
                filt_T_c = _filter_fft(
                    w_tot[sel_c, None] * raw_c.astype(np.float64), taper_tot, resp_tot, nfft, n_cores=n_cores
                )[:, lag_mask]
                del raw_c
                win_masks_c = (np.abs(lags_s)[None, :] >= t1_all[sel_c, None]) & (
                    np.abs(lags_s)[None, :] <= t2_all[sel_c, None]
                )
                loc_in_chunk = np.full(c_hi - c_lo, -1, dtype=np.int64)
                loc_in_chunk[sel_c - c_lo] = np.arange(sel_c.size, dtype=np.int64)

                for di, (f, gp, gp_sorted, s_off, nsub, _) in enumerate(day_meta):
                    if gp.size == 0:
                        continue
                    if gp_sorted:
                        k0 = int(np.searchsorted(gp, c_lo, side="left"))
                        k1 = int(np.searchsorted(gp, c_hi, side="left"))
                        if k0 >= k1:
                            continue
                        sub_gp = gp[k0:k1]
                        loc = loc_in_chunk[sub_gp - c_lo]
                        rel = np.flatnonzero(loc >= 0)
                        if rel.size == 0:
                            continue
                        cols = k0 + rel
                        gp_k = sub_gp[rel]
                        loc_k = loc[rel]
                    else:
                        in_range = np.flatnonzero((gp >= c_lo) & (gp < c_hi))
                        if in_range.size == 0:
                            continue
                        loc = loc_in_chunk[gp[in_range] - c_lo]
                        rel = np.flatnonzero(loc >= 0)
                        if rel.size == 0:
                            continue
                        cols = in_range[rel]
                        gp_k = gp[cols]
                        loc_k = loc[rel]

                    contig_cols = cols.size == (int(cols[-1]) - int(cols[0]) + 1)
                    col_sel = slice(int(cols[0]), int(cols[-1]) + 1) if contig_cols else cols
                    if handles is not None:
                        hd = handles[di]
                        ccf_k = hd["ccf"][:, col_sel, :]
                        cnt_k = hd["count"][:, col_sel].astype(np.float64)
                    else:
                        with h5py.File(f, "r") as hd:
                            ccf_k = hd["ccf"][:, col_sel, :]
                            cnt_k = hd["count"][:, col_sel].astype(np.float64)
                    w_sub = weights_all[s_off : s_off + nsub, gp_k] if has_weights else cnt_k
                    w_d = w_sub.sum(axis=0)
                    if nsub == 1:
                        y_d = ccf_k[0].astype(np.float64) * w_sub[0, :, None]
                    else:
                        y_d = np.einsum("sp,spl->pl", w_sub, ccf_k.astype(np.float64))
                    del ccf_k
                    act = (w_d > 0) & ((w_tot[gp_k] - w_d) > 1e-6 * w_tot[gp_k])
                    if not act.any():
                        continue
                    gp_a = gp_k[act]
                    loc_a = loc_k[act]
                    filt_y = _filter_fft(y_d[act], taper_day, resp_day, nfft, n_cores=n_cores)[:, lag_mask]
                    filt_ref = filt_T_c[loc_a] - filt_y
                    wm = win_masks_c[loc_a]
                    yw = filt_y * wm
                    rw = filt_ref * wm
                    num = np.sum(yw * rw, axis=1)
                    den = np.sqrt(np.sum(yw * yw, axis=1) * np.sum(rw * rw, axis=1))
                    sims = np.where(den > 1e-30, num / np.maximum(den, 1e-30), np.nan)
                    by_sta = by_sta_all[di]
                    for q_glob, val in zip(gp_a, sims):
                        if not np.isfinite(val):
                            continue
                        a, b = sta1[q_glob], sta2[q_glob]
                        if a in by_sta:
                            by_sta[a].append(val)
                        if b in by_sta:
                            by_sta[b].append(val)
                del filt_T_c, win_masks_c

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
    res = compute(step.path("stack.h5"), day_files, cfg["data"]["velocity_range_kms"], n_cores=n_cores)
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
