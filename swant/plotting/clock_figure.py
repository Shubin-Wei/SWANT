"""Figure of swant clock (5_clock/figures/clocks), from data/clocks.csv, stations.csv and bands.csv.

For multiple time windows: the daily correlations of up to 9 stations with a clock error, or of the 3 with the largest
offsets when none has one, each with the nearest station without an error that is far enough away for the waves of the two
directions to be separate (after Hable et al. 2018, fig. 2).  Dashed: where the waves would arrive with right clocks.  The
measured offsets are in clocks.csv.
For a single window (no daily files): a sorted error-bar plot of static offsets relative to the array median.
"""

import csv
import os

import h5py
import numpy as np
from scipy.signal import resample, sosfiltfilt

from ..step import data_dir
from ..steps import STEPS
from . import cc_figures, colours
from . import gmt as G
from .axes import Panel, dates

MAX_ALL_LABELS = 30
NAMED_TOP = 15
PANELS = 9
APART = 1.5  # wavelengths between the stations of a pair, at least


def _read_tables(step):
    with open(step.path("bands.csv")) as fh:
        band_rows = list(csv.DictReader(fh))
    quarter_s = float(band_rows[-1]["quarter_period_s"])
    with open(step.path("stations.csv")) as fh:
        sta_rows = list(csv.DictReader(fh))
    with open(step.path("clocks.csv")) as fh:
        clk_rows = list(csv.DictReader(fh))
    band = float(band_rows[-1]["fmin_hz"]), float(band_rows[-1]["fmax_hz"])
    return sta_rows, clk_rows, quarter_s, band


def make(cfg, step):
    sta_rows, clk_rows, quarter_s, band = _read_tables(step)
    stations = [r["station"] for r in sta_rows]
    checks = {r["station"]: r["check"] for r in sta_rows}
    max_abs = np.array([float(r["max_abs_offset_s"]) for r in sta_rows])
    drift_rng = np.array([float(r["drift_range_s"]) for r in sta_rows])
    mean_off = np.array([float(r["mean_offset_s"]) for r in sta_rows])
    mean_err = np.array([float(r["mean_error_s"]) for r in sta_rows])
    win_ids = sorted({int(r["window"]) for r in clk_rows})
    n_sta, n_win = len(stations), len(win_ids)

    raw_off = np.array([float(r["offset_s"]) for r in clk_rows])
    raw_var = np.array([float(r["var_s"]) for r in clk_rows])
    use_var = (not np.any(np.isfinite(raw_off))) and np.any(np.isfinite(raw_var))
    y_label = "Temporal shift vs stack (s, + = early)" if use_var else "Clock offset (s, + = early)"

    sort_metric = drift_rng if use_var else max_abs
    flagged_mask = np.array([checks[s] in ("offset", "drift/jump") for s in stations])
    order = np.argsort(np.where(flagged_mask, 1e6, 0.0) + np.nan_to_num(sort_metric, nan=-1.0))
    stations_sorted = [stations[i] for i in order]
    pos_map = {s: k for k, s in enumerate(stations_sorted)}
    win_map = {w: k for k, w in enumerate(win_ids)}

    mid_days = np.zeros(n_win, dtype=np.float64)
    grid = np.full((n_sta, n_win), np.nan, dtype=np.float64)
    for r in clk_rows:
        si = pos_map[r["station"]]
        wi = win_map[int(r["window"])]
        mid_days[wi] = float(r["mid_day"])
        grid[si, wi] = float(r["var_s"]) if use_var else float(r["offset_s"])

    finite = grid[np.isfinite(grid)]
    vmax_line = float(max(quarter_s * 1.5, (np.max(np.abs(finite)) * 1.12) if finite.size else 1.0))
    vmax_line = float("%.2g" % max(vmax_line, 0.1))

    if n_win == 1:
        _draw_single(
            cfg, step, stations_sorted, mean_off[order], mean_err[order], checks, quarter_s, vmax_line, y_label
        )
    else:
        _draw_multi(cfg, step, stations_sorted, mid_days, np.nan_to_num(grid), checks, band)


def _draw_single(cfg, step, stations, off, err, checks, quarter_s, vmax, y_label):
    n_sta = len(stations)
    w_cm = 12.0
    h_cm = max(5.5, min(14.0, 0.25 * n_sta + 2.0))

    def draw(cv, relief):
        fig = cv.at(0.0, 0.0)
        at = dict(region=[-vmax, vmax, -0.5, n_sta - 0.5], projection="X%.2fc/%.2fc" % (w_cm, h_cm))
        fig.basemap(frame=["WSne", "xaf+l%s" % y_label, "yaf+lStation rank"], **at)
        for x0 in (-quarter_s, quarter_s):
            fig.plot(x=[x0, x0], y=[-0.5, n_sta - 0.5], pen="0.6p,black,3_3", **at)
        fig.plot(x=[0, 0], y=[-0.5, n_sta - 0.5], pen="0.4p,gray60", **at)
        for k, (s, v, e) in enumerate(zip(stations, off, err)):
            if not np.isfinite(v):
                continue
            bad = checks[s] in ("offset", "drift/jump")
            col = colours.RED if bad else colours.BLACK
            fig.plot(x=[v - 2 * e, v + 2 * e], y=[k, k], pen="0.7p,%s" % col, **at)
            fig.plot(x=[v], y=[k], style="c0.14c", fill=col, **at)
            if bad or n_sta <= MAX_ALL_LABELS or k >= n_sta - NAMED_TOP:
                fig.text(
                    x=v + 2 * e + 0.03 * vmax if v >= 0 else v - 2 * e - 0.03 * vmax,
                    y=k,
                    text=s,
                    font="6p,%s,%s" % (G.FONT, col),
                    justify="ML" if v >= 0 else "MR",
                    no_clip=True,
                    **at,
                )

    with step.figure("clocks"):
        G.draw(cfg, draw, step.fig("clocks"), step.say)


def _draw_multi(cfg, step, stations, mid_days, offsets, checks, band):
    wrong = [k for k, s in enumerate(stations) if checks[s] in ("offset", "drift/jump")][::-1]  # the largest first
    right = {s for s in stations if checks[s] == ""} or set(stations)
    some = [stations[k] for k in wrong[:PANELS] or range(len(stations))[:-4:-1]]
    clock = {s: (mid_days, offsets[k]) for k, s in enumerate(stations)}
    data = data_dir(cfg, STEPS["cc"].folder)
    with h5py.File(os.path.join(data, "stack.h5"), "r") as h:
        pairs = np.array([h["sta1"][:].astype(str), h["sta2"][:].astype(str)]).T
        distance, fs = h["dist_km"][:], float(h.attrs["fs"])
    slow, fast = cfg["data"]["velocity_range_kms"]
    apart = APART * np.sqrt(slow * fast / band[0] / band[1])
    views = [_daily(data, s, right, pairs, distance, fs, band, (slow, fast), apart, clock) for s in some]
    views = [v for v in views if v]
    if not views:
        return
    ncol = min(3, len(views))
    w, h = 5.4, 5.6

    def draw(cv, relief):
        import xarray as xr

        cpt = cv.cpt("ccf", colours.CORRELATION, -1, 1)
        for i, (station, other, r, start, lag, rows, arrival) in enumerate(views):
            col, row = i % ncol, i // ncol
            fig = cv.at(col * (w + 0.55), -row * (h + 1.9))
            ax = Panel((lag[0], lag[-1]), (start[0], start[-1] + 86400), w, h)
            grid = xr.DataArray(rows, coords=dict(y=start + 43200, x=lag), dims=("y", "x"))
            fig.grdimage(grid, cmap=cpt, nan_transparent=True, **ax.at)
            for side in (-arrival, arrival):
                fig.plot(x=[side, side], y=ax.y, pen="0.9p,black,4_3", **ax.at)
            marks, label, _ = dates(cv, "dates%d" % i, *ax.y, 6)
            ax.frame(fig, "Lag time (s)", label, left=col == 0, y=marks)
            ax.title(fig, "%s\u2013%s, %.3g km: %s" % (station, other, r, checks[station] or "no error"))
        cv.at(0, -((len(views) - 1) // ncol) * (h + 1.9))
        place = "x%.2fc/-1.35c+w6c/0.28c+h+jTC" % ((ncol * (w + 0.55) - 0.55) / 2)
        cv.colorbar(6, 8, 9, cmap=cpt, position=place, frame=["xa1f0.5+lNormalised amplitude"])

    with step.figure("clocks"):
        G.draw(cfg, draw, step.fig("clocks"), step.say)


def _daily(data, station, right, pairs, distance, fs, band, velocities, apart, clock):
    """(station, other, distance, starts of the days (s), lags, correlations [day, lag], lag of the waves with right clocks)
    of the nearest pair of the station with one of right; None without daily correlations."""
    mine = (pairs == station).any(axis=1)
    other = np.where(pairs[:, 0] == station, pairs[:, 1], pairs[:, 0])
    ok = np.flatnonzero(mine & np.isin(other, list(right)))
    far = ok[distance[ok] >= apart]
    if not len(ok):
        return None
    p = far[np.argmin(distance[far])] if len(far) else ok[np.argmax(distance[ok])]
    x, weight, start, _ = cc_figures.pair_rows(os.path.join(data, "days"), p)
    if not len(x):
        return None
    day = np.floor(start / 86400)
    days = np.arange(day[0], day[-1] + 1)
    x = np.array([(weight * (day == d)) @ x for d in days])
    if pairs[p, 0] != station:  # an early clock moves the waves to later lags
        x = x[:, ::-1]
    up, n = max(1, int(np.ceil(12 * band[1] / fs))), x.shape[1]
    x = resample(sosfiltfilt(cc_figures._sos(fs, band), x, axis=1), up * n, axis=1)
    x[~np.isin(days, day)] = np.nan
    x /= np.abs(x).max(axis=1, keepdims=True)
    lag = (np.arange(up * n) / up - n // 2) / fs
    r = distance[p]
    shift = np.interp(days - days[0] + 1, *clock[station]) - np.interp(days - days[0] + 1, *clock[other[p]])
    window = np.linspace(r / velocities[1], r / velocities[0], 400)
    both = [np.interp(side * window + s, lag, row) for row, s in zip(x, shift) for side in (-1, 1) if row[0] == row[0]]
    arrival = window[np.argmax(np.abs(np.sum(both, axis=0)))]
    shown = np.abs(lag) <= r / velocities[0] + 2 / band[1] + np.abs(shift).max()
    return station, other[p], r, days * 86400, lag[shown], x[:, shown], arrival
