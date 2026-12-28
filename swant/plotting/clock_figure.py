"""Figure of swant clock (5_clock/figures/clocks), from data/clocks.csv, stations.csv and bands.csv.

For multiple time windows:
  - Top panel: station x window colour grid of estimated clock offsets (s, + = early), sorted by max |offset| so
    flagged stations appear at the top.  All stations are named when there are at most 30, otherwise the flagged.
  - Bottom panel: offset vs day for every station (grey: unflagged; colour: flagged, up to 8 named), with
    dashed lines at +/- quarter_period_s (1 / (4 fmax)).
  When static offsets are all NaN (uneven noise), temporal shift vs stack (var_s) is plotted instead.
For a single window (no daily files): a sorted error-bar plot of static offsets relative to the array median.
"""

import csv

import numpy as np
import xarray as xr

from . import colours
from . import gmt as G

MAX_ALL_LABELS = 30
NAMED_TOP = 15
NAMED_CURVES = 8


def _read_tables(step):
    with open(step.path("bands.csv")) as fh:
        band_rows = list(csv.DictReader(fh))
    quarter_s = float(band_rows[-1]["quarter_period_s"])
    with open(step.path("stations.csv")) as fh:
        sta_rows = list(csv.DictReader(fh))
    with open(step.path("clocks.csv")) as fh:
        clk_rows = list(csv.DictReader(fh))
    return sta_rows, clk_rows, quarter_s


def _spread(ys, lo, hi, min_gap):
    """Move y label positions slightly so adjacent station names do not overlap."""
    if len(ys) <= 1:
        return ys
    order = np.argsort(ys)
    pos = np.asarray(ys[order], dtype=np.float64).copy()
    for i in range(1, len(pos)):
        if pos[i] - pos[i - 1] < min_gap:
            pos[i] = pos[i - 1] + min_gap
    if pos[-1] > hi:
        pos -= pos[-1] - hi
    if pos[0] < lo:
        pos = np.linspace(lo, hi, len(pos))
    out = np.empty_like(pos)
    out[order] = pos
    return out


def make(cfg, step):
    sta_rows, clk_rows, quarter_s = _read_tables(step)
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
    errs = np.full((n_sta, n_win), np.nan, dtype=np.float64)
    for r in clk_rows:
        si = pos_map[r["station"]]
        wi = win_map[int(r["window"])]
        mid_days[wi] = float(r["mid_day"])
        grid[si, wi] = float(r["var_s"]) if use_var else float(r["offset_s"])
        errs[si, wi] = float(r["var_error_s"]) if use_var else float(r["error_s"])

    finite = grid[np.isfinite(grid)]
    vmax_grid = float(max(quarter_s * 1.5, np.percentile(np.abs(finite), 98) if finite.size else 1.0))
    vmax_grid = float("%.2g" % max(vmax_grid, 0.1))
    vmax_line = float(max(quarter_s * 1.5, (np.max(np.abs(finite)) * 1.12) if finite.size else 1.0))
    vmax_line = float("%.2g" % max(vmax_line, 0.1))

    if n_win == 1:
        _draw_single(
            cfg, step, stations_sorted, mean_off[order], mean_err[order], checks, quarter_s, vmax_line, y_label
        )
    else:
        _draw_multi(cfg, step, stations_sorted, mid_days, grid, errs, checks, quarter_s, vmax_grid, vmax_line, y_label)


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


def _draw_multi(cfg, step, stations, mid_days, grid, errs, checks, quarter_s, vmax_grid, vmax_line, y_label):
    n_sta, n_win = grid.shape
    w_cm = 12.5
    h_top = max(4.8, min(9.5, 0.22 * n_sta + 1.8))
    h_bot = 5.2
    gap_cm = 1.4
    dx = float(np.median(np.diff(mid_days))) if n_win > 1 else 1.0
    x0, x1 = float(mid_days[0] - 0.5 * dx), float(mid_days[-1] + 0.5 * dx)

    def draw(cv, relief):
        # Draw bottom panel first so colorbar on the top panel cannot disturb bottom axes
        fig = cv.at(0.0, 0.0)
        at_bot = dict(region=[x0, x1, -vmax_line, vmax_line], projection="X%.2fc/%.2fc" % (w_cm, h_bot))
        fig.basemap(frame=["WSne", "xaf+lDay", "yaf+l%s" % y_label], **at_bot)
        for q in (-quarter_s, quarter_s):
            fig.plot(x=[x0, x1], y=[q, q], pen="0.6p,black,3_3", **at_bot)
        fig.plot(x=[x0, x1], y=[0.0, 0.0], pen="0.4p,gray60", **at_bot)

        flagged = [k for k in range(n_sta) if checks[stations[k]] in ("offset", "drift/jump")]
        for k in range(n_sta):
            if k in flagged:
                continue
            ok = np.isfinite(grid[k])
            if ok.any():
                fig.plot(x=mid_days[ok], y=grid[k, ok], pen="0.4p,gray75", **at_bot)

        show = flagged[-NAMED_CURVES:]
        label_y = []
        label_info = []
        for c_idx, k in enumerate(show):
            ok = np.isfinite(grid[k])
            if not ok.any():
                continue
            col = colours.LINES[c_idx % len(colours.LINES)]
            fig.plot(x=mid_days[ok], y=grid[k, ok], pen="1.2p,%s" % col, **at_bot)
            fig.plot(x=mid_days[ok], y=grid[k, ok], style="c0.12c", fill=col, **at_bot)
            last = int(np.flatnonzero(ok)[-1])
            label_y.append(float(grid[k, last]))
            label_info.append((stations[k], col))
        if label_y:
            y_pos = _spread(np.array(label_y), -0.9 * vmax_line, 0.9 * vmax_line, 0.14 * vmax_line)
            for yp, (sname, col) in zip(y_pos, label_info):
                fig.text(
                    x=x1 + 0.015 * (x1 - x0),
                    y=yp,
                    text=sname,
                    font="6.5p,%s,%s" % (G.FONT, col),
                    justify="ML",
                    no_clip=True,
                    **at_bot,
                )

        # Top panel: station x window colour grid with station names on Y-axis
        fig = cv.at(0.0, h_bot + gap_cm)
        at_top = dict(region=[x0, x1, -0.5, n_sta - 0.5], projection="X%.2fc/%.2fc" % (w_cm, h_top))
        cpt = cv.cpt("clock", colours.CHANGE, -vmax_grid, vmax_grid)
        x_coords = np.linspace(mid_days[0], mid_days[-1], n_win)
        da = xr.DataArray(grid, coords=dict(y=np.arange(n_sta, dtype=float), x=x_coords), dims=("y", "x"))
        fig.grdimage(da, cmap=cpt, nan_transparent=True, **at_top)
        fig.basemap(frame=["wSne", "xaf"], **at_top)

        label_idx = list(range(n_sta)) if n_sta <= MAX_ALL_LABELS else flagged
        fsize = 6.0 if len(label_idx) <= 22 else 5.0
        gap = 1.3 * fsize * 2.54 / 72 * n_sta / h_top  # of the names, in rows
        rows = _spread(np.array(label_idx, float), -0.5, n_sta - 0.5, gap)
        for k, row in zip(label_idx, rows):
            col = colours.RED if k in flagged else colours.BLACK
            left = [x0 - part * (x1 - x0) for part in (0.0, 0.01, 0.03, 0.04)]
            fig.plot(x=left, y=[k, k, row, row], pen="0.3p,%s" % col, no_clip=True, **at_top)
            fig.text(
                x=x0 - 0.045 * (x1 - x0),
                y=float(row),
                text=stations[k],
                font="%.1fp,%s,%s" % (fsize, G.FONT, col),
                justify="MR",
                no_clip=True,
                **at_top,
            )

        cv.colorbar(
            h_top,
            cmap=cpt,
            position="JMR+w%.2fc/0.30c+o0.45c/0c" % (0.85 * h_top),
            frame=["xaf+l%s" % y_label],
        )

    with step.figure("clocks"):
        G.draw(cfg, draw, step.fig("clocks"), step.say)
