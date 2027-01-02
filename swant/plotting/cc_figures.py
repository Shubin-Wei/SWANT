"""Figures of step 2 (2_cc/figures):

ccf_waveforms.png   the stacked correlations against the distance between the stations, a panel for each component: ZZ, or
                    RR and TT (data.wave: love).  One pair for each of the distance bins (TRACES at most): of the pairs
                    recorded about as long as the best ones, that nearest the middle of the bin, at its own distance; a
                    trace for every pair would be a black sheet, and a stack of the bin would cancel waves shorter than
                    its width.  Each trace is normalised to its largest value, its positive part filled.
ccf_image.png       the same as an image of all pairs: averaged in distance bins, as plot_all_moveout of NoisePy, Taylor et
                    al. (2019, Solid Earth, fig. 2: 200 bins) and Jiang & Denolle (2022, JGR, fig. 3: 80 bins); the bin
                    is the longest distance / 100 rounded down to 1-2-5 (100 to 250 bins); bins without a pair are white.
                    Each pair is normalised to its largest value, the image divided by its 98th percentile.
                    Both in the sub-band of the correlation band (bands) where the most pairs reach disp.snr_min on both
                    lag sides (band_shown), with edges at periods on the 1-2-5 sequence (a trace of a wider band is ruled by its strongest period, that of a narrower one is
                    close to a sine).  Lags to PERIODS periods of the band's lowest frequency, but at least to the arrival
                    at the longest distance of the geometric mean of the two velocities below, so that the moveout stays
                    in the panel, and at most to 1.1 x that of the slowest; rounded up to geo.ROUND (at most cc.maxlag_s).
                    Shaded below the wave forms: the lags between the fastest and the slowest velocity of
                    data.velocity_range_kms.  Surface waves appear as a moveout there, on both sides when the noise
                    comes from all directions.
ccf_time_<pair>.png three pairs (short, middle, long path) in the same band: the correlation of every day (of every
                    sub-stack when there are fewer than DAYS days; of long records the running mean of AVERAGE days),
                    each normalised to its largest value, blank where the pair has no data; dashed: the lags between the
                    two velocities above; above it the stack of all (a stable arrival means a stable correlation; a day that
                    differs points at a problem of a station on that day or at a strong local source).
                    Not drawn for correlations read from files (correlations.folder), which have no sub-stacks.
noise_direction.png where the noise comes from: the beam power of the correlations (swant.beam) per sub-band against
                    azimuth (north up, clockwise) and horizontal slowness, in dB below its largest value, as in
                    Cheng et al. (2021, fig. 3).  Surface waves lie on a ring at their slowness; an evenly coloured
                    ring means noise from all directions.  A line array cannot tell the two sides of the line apart
                    (the figure is symmetric about it).  Not drawn for Love waves: the transverse direction differs
                    from pair to pair, so that the correlations are not those of one record per station.
Bands are named by period or by frequency (swant.periods).
"""

import json
import math
import os

import h5py
import numpy as np
from scipy.fft import set_workers
from scipy.signal import butter, resample, sosfiltfilt

from .. import beam, resources
from ..disp_pairs import branch_snr
from ..geo import ROUND, nice_number
from ..periods import by_period, told_band
from ..signal import branches
from . import colours, style
from . import gmt as G
from .axes import Panel, dates, legend, segments, symbol

CHUNK = 2000  # pairs read and filtered at a time
STEPS = (1.0, 2.0, 5.0)
TRACES = 60  # distance bins of the wave forms, at most (display choice)
TRACE = 1.05  # largest amplitude of a trace, in bins (display choice)
SHORT_S = 0.5  # periods below this go into one band
PERIODS = 20  # lag shown: about this many periods of a band's lowest frequency (display choice)
DAYS = 10  # fewer days: a row for every sub-stack (display choice)
DB = 12.0  # range of the beam power shown (dB below the largest)
AVERAGE = 9  # days averaged for a row of the correlation through time, when there are at least three times as many


def bands(fmin, fmax):
    """Frequency bands (low, high) of the correlation band cut at the periods on 1-2-5 inside it, those below SHORT_S
    left out (the shortest periods in one band); pieces narrower than a factor 1.5 left out; a band too narrow to be
    cut is one band."""
    t0, t1 = 1 / fmax, 1 / fmin
    k0, k1 = math.floor(math.log10(t0)), math.ceil(math.log10(t1))
    p = [float("%.6g" % (s * 10.0**k)) for k in range(k0, k1 + 1) for s in STEPS]
    e = [t0] + sorted(v for v in p if t0 < v < t1 and v >= SHORT_S) + [t1]
    pieces = [(a, b) for a, b in zip(e[:-1], e[1:]) if b / a >= 1.5] or [(t0, t1)]
    return [(float("%.6g" % (1 / b)), float("%.6g" % (1 / a))) for a, b in reversed(pieces)]


def band_shown(bs, snr, snr_min):
    """The band of bs where the most pairs reach snr_min on both lag sides (snr: branch_snrs), the one nearest the middle
    of bs of equal ones."""
    both = [int(np.sum(np.min(snr[b], axis=0) >= snr_min)) for b in bs]
    return bs[max(range(len(bs)), key=lambda k: (both[k], -abs(k - len(bs) // 2)))]


def bin_width(dmax):
    """Distance bins: a hundredth of the longest distance rounded down to 1-2-5, 100 to 250 bins."""
    return nice_number(dmax / 100, "down", STEPS)


def window(band, dmax, vel, maxlag):
    """Lag shown for a band: PERIODS periods of its lowest frequency, at least the arrival at dmax of the geometric mean
    of the velocities vel (fast, slow), at most 1.1 x that of the slowest; rounded up to ROUND (at most maxlag)."""
    t = min(max(PERIODS / band[0], dmax / math.sqrt(vel[0] * vel[1])), 1.1 * dmax / vel[1])
    return min(maxlag, nice_number(t, "up", ROUND))


def lag_window(dist, v_slow, maxlag, extra=1.1):
    """Lag shown: the slowest velocity's arrival at `dist` times `extra`, rounded up to 1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6
    or 8 x 10^n."""
    t = max(extra * dist / v_slow, 1e-3)
    e = 10.0 ** math.floor(math.log10(t))
    nice = min(m * e for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if m * e >= t * (1 - 1e-9))
    return float(min(maxlag, nice))


def _sos(fs, band):
    lo, hi = band[0], min(band[1], 0.45 * fs)
    return butter(4, (lo, hi), btype="band", fs=fs, output="sos")


def make(cfg, step):
    with h5py.File(step.path("stack.h5"), "r") as h:
        fs, maxlag = float(h.attrs["fs"]), float(h.attrs["maxlag"])
        fmin, fmax = float(h.attrs["fmin"]), float(h.attrs["fmax"])
        cnt, dist, has_days = h["count"][:], h["dist_km"][:], h["days"].size > 0
        names = ["%s_%s" % (a.decode(), b.decode()) for a, b in zip(h["sta1"][:], h["sta2"][:])]
        idx = np.where(cnt > 0)[0]
        if idx.size == 0:
            return
        order = idx[np.argsort(dist[idx])]
        long = cnt >= 0.8 * cnt.max()  # recorded about as long as the best pairs
        vel = tuple(float(v) for v in cfg["data"]["velocity_range_kms"])[::-1]  # fast, slow
        bs = bands(fmin, fmax)
        snr, dlim, snr_min = branch_snrs(cfg, h, order, dist, bs, vel, fs, maxlag)
        band = band_shown(bs, snr, snr_min)
        lags = window(band, float(dist[idx].max()), vel, maxlag)
        love = cfg["data"]["wave"] == "love"
        threads, _ = resources.cores(cfg["cores"])
        parts = {"ZZ": "ccf"} if not love else {"RR": "ccf_rr", "TT": "ccf"} if "ccf_rr" in h else {"TT": "ccf"}
        parts = {name: section(h[key], order, dist, long, fs, band, lags, threads) for name, key in parts.items()}
    period = by_period((fmin, fmax))
    branch_log(step, snr, dlim, snr_min, period)
    step.say(
        "  correlations against distance to %.3g km: %s, the band with the most pairs above that SNR on both branches, "
        "lags to %g s" % (dist[idx].max(), told_band(*band, period), lags)
    )
    for name, kind in (("ccf_waveforms", False), ("ccf_image", True)):
        with step.figure(name):
            sections(cfg, parts, vel, style.band_text(*band, period), step.fig(name), kind, step.say)
    if cfg["data"]["array"] == "areal" and not love:  # a line resolves only the slowness along it
        with step.figure("noise_direction"):
            noise_direction(cfg, step, beam.bands_power(step.path("stack.h5"), idx, bs, vel[1]), vel[0], period)
    if not has_days:  # correlations read from files
        return
    q = order[long[order]]
    picks = [int(q[np.argmin(np.abs(dist[q] - dist[order[int(f * (order.size - 1))]]))]) for f in (0.25, 0.5, 0.9)]
    for p in dict.fromkeys(picks):
        with step.figure("ccf_time_" + names[p]):
            through_time(cfg, step, p, names[p], float(dist[p]), fs, maxlag, band, vel, period)


def section(ccf, order, dist, long, fs, band, lags, threads=1):
    """The correlations ccf [pair, lag] of the pairs order (by distance) in a band, to the lag lags
    -> dict(t: lags; image [bin, lag], width: the average in distance bins and their width; at, traces [bin, lag]: one
    pair of each of the wider bins of the wave forms)."""
    d = dist[order]
    width, wide = bin_width(d[-1]), nice_number(d[-1] / TRACES, "up", STEPS)
    row = np.floor(d / width).astype(int)
    at, traces = [], []
    best = {}  # of each wide bin the pair nearest its middle, of those with the most data
    for k in np.lexsort((np.abs(d / wide % 1 - 0.5), ~long[order])):
        best.setdefault(int(d[k] / wide), k)
    shown = set(best.values())
    n = ccf.shape[1]
    up = max(1, math.ceil(12 * band[1] / fs))  # band-limited interpolation, for drawing
    t = (np.arange(up * n) / up - n // 2) / fs
    keep = np.abs(t) <= lags * (1 + 1e-9)
    image = np.zeros((row[-1] + 1, keep.sum()))
    for c0 in range(0, order.size, CHUNK):
        k = c0 + np.argsort(order[c0 : c0 + CHUNK])  # h5py reads in increasing order
        x = ccf[order[k]].astype(np.float64)
        y = sosfiltfilt(_sos(fs, band), x - x.mean(axis=1, keepdims=True), axis=1)
        with set_workers(threads):
            y = (resample(y, up * n, axis=1) if up > 1 else y)[:, keep]
        y /= np.abs(y).max(axis=1, keepdims=True) + 1e-30
        np.add.at(image, row[k], y)
        for i, trace in zip(k, y):
            if i in shown:
                at.append(d[i])
                traces.append(trace.copy())  # a view would keep all of the chunk
    image /= np.abs(image).max(axis=1, keepdims=True) + 1e-30
    image = np.clip(image / np.percentile(np.abs(image[image.any(axis=1)]), 98), -1, 1)
    return dict(t=t[keep], image=image, width=width, at=np.array(at), traces=np.array(traces), wide=wide)


def sections(cfg, parts, vel, band, out, image, log=print):
    """{component: section} side by side, against distance upwards: as wave forms or as an image."""
    n = len(parts)
    w, h, gap = {1: 9.5, 2: 7.5}[n], 11.0, 0.7
    top = max(len(s["image"]) * s["width"] if image else s["at"].max() + TRACE * s["wide"] for s in parts.values())

    def make(cv, relief):
        fig = cv.fig
        red_blue = cv.cpt("ccf", colours.CORRELATION, -1, 1)
        for k, (name, s) in enumerate(parts.items()):
            cv.at(k * (w + gap), 0)
            t = s["t"]
            ax = Panel((t[0], t[-1]), (0, top), w, h)
            if not image:
                for side in (-1, 1):
                    edges = [0, side * top / vel[0], side * top / vel[1]]
                    fig.plot(x=edges, y=[0, top, top], fill=colours.ARRIVALS, close=True, **ax.at)
            if image:
                y = s["width"] * (np.arange(len(s["image"])) + 0.5)
                ax.image(fig, t, y, s["image"].T, red_blue)
            else:
                size = TRACE * s["wide"]
                close = lambda d, y: (np.r_[t[0], t, t[-1]], d + size * np.r_[0, np.maximum(y, 0), 0])  # noqa: E731
                filled = segments(cv, "filled%d" % k, [close(d, y) for d, y in zip(s["at"], s["traces"])])
                wiggles = segments(cv, "lines%d" % k, [(t, d + size * y) for d, y in zip(s["at"], s["traces"])])
                fig.plot(data=filled, fill="black", **ax.at)
                fig.plot(data=wiggles, pen="0.25p,black", **ax.at)
            ax.frame(fig, "Lag time (s)", "Distance (km)", left=k == 0)
            ax.title(fig, "%s, %s" % (name, band))
        if not image:
            band_of = symbol("s", 0.3, colours.ARRIVALS, "0.3p,gray60", "%g\u2013%g km/s" % vel[::-1])
            legend(ax, fig, [band_of], "TR", inside=False)
        if image:
            place = "JMR+o0.35c/0c+w5c/0.28c"
            cv.colorbar(5, 8, 9, cmap=red_blue, position=place, frame=["xa1f0.5+lNormalised amplitude"], **ax.at)

    return G.draw(cfg, make, out, log)


def branch_snrs(cfg, h, order, dist, bs, vel, fs, maxlag):
    """Signal-to-noise ratio of the branches, of the pairs whose signal window is clear of zero lag and ends inside the
    lag window -> ({band: (positive, negative)}, {band: (km, km) of these pairs})."""
    wavelengths = float(cfg["disp"]["min_wavelengths"])
    dlim = {b: (wavelengths * vel[0] / math.sqrt(b[0] * b[1]), vel[1] * maxlag) for b in bs}
    snr = {b: [np.zeros((2, 0))] for b in bs}
    for c0 in range(0, order.size, CHUNK):
        sel = np.sort(order[c0 : c0 + CHUNK])
        x = h["ccf"][sel].astype(np.float64)
        x -= x.mean(axis=1, keepdims=True)
        d = dist[sel]
        for b in bs:
            n = (d >= dlim[b][0]) & (d <= dlim[b][1])
            if n.any():
                y = sosfiltfilt(_sos(fs, b), x[n], axis=1)
                snr[b].append(np.array(branch_snr(*branches(y, fs, maxlag), d[n], fs, vel, b[0])))
    return {b: np.concatenate(v, axis=1) for b, v in snr.items()}, dlim, float(cfg["disp"]["snr_min"])


def branch_log(step, data, dlim, snr_min, period=False):
    """Log, per band {band: (snr_pos, snr_neg)}, the fraction of pairs passing snr_min on both branches and on one
    (one-sided noise), and the bands with no pair within their distances dlim {band: (km, km)}."""
    for b, (sp, sn) in data.items():
        n = sp.size
        if not n:
            step.say(
                "  branches %s: no pair %.3g-%.3g km long (signal window clear of zero lag: "
                "disp.min_wavelengths wavelengths at the fastest velocity; inside cc.maxlag_s)"
                % (told_band(*b, period), *dlim[b])
            )
            continue
        both, one = int(((sp >= snr_min) & (sn >= snr_min)).sum()), int(((sp >= snr_min) ^ (sn >= snr_min)).sum())
        step.say(
            "  branches %s: SNR >= %g (disp.snr_min): both branches %d/%d (%.1f %%), one branch %d/%d (%.1f %%)"
            % (told_band(*b, period), snr_min, both, n, 100.0 * both / n, one, n, 100.0 * one / n)
        )


def noise_direction(cfg, step, beams, v_fast, period):
    """Beam power of {band: (slowness, power [slowness, beam.AZIMUTHS], lobe width)}: azimuth the noise comes from
    (north up, clockwise), radius the slowness, dB below the largest value of the band.  All bands share the radius, 1.5
    times the largest slowness of a maximum: a band with its maximum near zero slowness (steep body waves, or a signal
    common to the stations) then still shows the slownesses of its surface waves.  A maximum faster than v_fast, the
    fastest phase velocity expected, by more than half the width of the main lobe (the beam resolves no less) is told not
    to be a surface wave, in the log."""
    peak = max(s[np.argmax(q.max(axis=1))] for s, q, _ in beams.values())
    top = min(min(s[-1] for s, _, _ in beams.values()), nice_number(1.5 * peak, "up", STEPS) if peak else np.inf)
    shown = []
    for b, (s, power, width) in beams.items():
        i, j = np.unravel_index(int(np.argmax(power)), power.shape)
        fast = s[i] + 0.5 * width < 1 / v_fast
        step.say(
            "  noise direction %s: largest beam power from azimuth %g deg, slowness %.3g s/km (%.3g km/s)%s"
            % (
                told_band(*b, period),
                beam.AZIMUTHS[j],
                s[i],
                1 / max(s[i], 1e-9),
                ": faster than data.velocity_range_kms, %g km/s, so not a surface wave but steep body waves or a signal "
                "common to the stations; its azimuth says nothing about the direction of the surface waves" % v_fast
                if fast
                else "",
            )
        )
        db = 10 * np.log10(np.maximum(power / power[i, j], 10 ** (-DB / 10)))
        shown.append((style.band_text(*b, period), s, db, beam.AZIMUTHS[j]))
    ncol = min(3, len(beams)) if len(beams) != 4 else 2
    nrow = math.ceil(len(beams) / ncol)
    size, gx, gy = 5.6, 1.9, 1.9

    def make(cv, relief):
        cpt = cv.cpt("beam", colours.SPECTRUM, -DB, 0)
        for k, (band, s, db, azimuth) in enumerate(shown):
            cv.at(1 + k % ncol * (size + gx), 1 + (nrow - 1 - k // ncol) * (size + gy))
            polar(cv, s, db, top, size, cpt, azimuth)
            cv.fig.text(x=0, y=0, text=band, font="9p,%s" % G.FONT, justify="CB", no_clip=True,
                        offset="0c/%.2fc" % (size / 2 + 0.75), region=[-1, 1, -1, 1], projection="X%gc" % size)  # fmt: skip
        height = nrow * (size + gy) - gy
        length = min(7.0, 0.85 * height)
        cv.at(1 + ncol * (size + gx) - gx + 1.2, 1)
        cv.colorbar(length, 8, 9, cmap=cpt, position="x0c/%.2fc+w%.2fc/0.3c+jML" % (height / 2, length),
                    region=[0, 1, 0, 1], projection="X1c", frame=["xa3f1+lBeam power (dB)"])  # fmt: skip

    return G.draw(cfg, make, step.fig("noise_direction"), step.say)


def polar(canvas, s, v, top, size, cpt, peak):
    """v [slowness, beam.AZIMUTHS] in a circle: north up, clockwise, slowness from 0 to top outwards; its numbers away from
    the azimuth peak of the maximum."""
    import xarray as xr
    from scipy.interpolate import RectBivariateSpline

    fig, at = canvas.fig, dict(region=[0, 360, 0, float(top)], projection="P%gc+a" % size)
    az = np.r_[beam.AZIMUTHS, 360.0]
    fine_s, fine_az = np.linspace(0, top, 201), np.linspace(0, 360, 721)
    fine = np.clip(RectBivariateSpline(s, az, np.c_[v, v[:, :1]])(fine_s, fine_az), v.min(), v.max())
    grid = xr.DataArray(fine, coords=dict(r=fine_s, a=fine_az), dims=("r", "a"))
    fig.grdimage(grid, cmap=cpt, dpi=300, **at)
    ring = nice_number(top / 4, "up", (1.0, 1.5, 2.0, 2.5, 5.0))
    azimuth = max((22.5, 67.5, 112.5, 157.5), key=lambda a: abs((a - peak + 180) % 360 - 180))
    radii = np.arange(1, int(np.ceil(top / ring - 1e-6))) * ring
    circle = np.linspace(0, 360, 361)
    lines = [(circle, np.full(361, r)) for r in (*radii, top)] + [([a, a], [0, top]) for a in range(0, 360, 45)]
    fig.plot(data=segments(canvas, "polar", lines), pen="0.4p,gray35", straight_line=True, **at)
    fig.basemap(frame="+n", **at)
    for a in range(0, 360, 45):
        x, y = np.sin(np.radians(a)), np.cos(np.radians(a))
        fig.text(x=a, y=top, text="%d\u00b0" % a, font="8p,%s" % G.FONT, no_clip=True,
                 offset="%.2fc/%.2fc" % ((0.42 + 0.08 * abs(x)) * x, 0.3 * y), **at)  # fmt: skip
    for r in radii:
        fig.text(x=azimuth, y=r, text="%g" % r, font="7p,%s,black=1.6p,white" % G.FONT, **at)
        fig.text(x=azimuth, y=r, text="%g" % r, font="7p,%s" % G.FONT, **at)
    fig.text(x=270, y=top / 2, text="slowness (s/km)", font="7p,%s,black=1.6p,white" % G.FONT, offset="0c/0.2c", **at)
    fig.text(x=270, y=top / 2, text="slowness (s/km)", font="7p,%s" % G.FONT, offset="0c/0.2c", **at)


def pair_rows(days, p):
    """Sub-stacks of pair p, from the files of the folder days, in time order -> (rows, segment counts, start times (s since 1970), length (s))."""
    rows, w, start, length = [], [], [], 86400.0
    for f in sorted(f for f in os.listdir(days) if f.endswith(".h5")):
        with h5py.File(os.path.join(days, f), "r") as h:
            gp = h["pair"][:]
            k = np.searchsorted(gp, p)
            if k >= gp.size or gp[k] != p:
                continue
            ns = h["count"].shape[0]
            length = 86400.0 / ns
            for s in range(ns):
                n = h["count"][s, k]
                if n > 0:
                    rows.append(h["ccf"][s, k].astype(np.float64))
                    w.append(float(n))
                    start.append(np.datetime64(f[:-3]).astype("datetime64[s]").astype(float) + s * length)
    return np.array(rows), np.array(w), np.array(start), length


def through_time(cfg, step, p, name, d, fs, maxlag, band, vel, period):
    x, w, start, length = pair_rows(step.path("days"), p)
    if len(x) < 2:
        return
    from ..spectral_lines import apply_notches

    with h5py.File(step.path("stack.h5"), "r") as h:  # the notches of the stack (cc.notch_hz) on its sub-stacks
        x = apply_notches(x, fs, json.loads(h.attrs["notches_hz"]))
    if np.ptp(start) >= DAYS * 86400:  # a row for every day: the average of its segments
        length = 86400.0
        day = np.floor(start / length)
        start = np.unique(day) * length
        x = np.array([np.average(x[day * length == t], axis=0, weights=w[day * length == t]) for t in start])
        w = np.array([w[day * length == t].sum() for t in start])
    n = x.shape[1]
    up = max(1, math.ceil(12 * band[1] / fs))  # band-limited interpolation, for drawing
    t = (np.arange(up * n) / up - n // 2) / fs
    tmax = min(maxlag, lag_window(d, vel[1], maxlag, extra=1.2) + 2 / band[0])
    keep = np.abs(t) <= tmax
    sos = _sos(fs, band)

    def drawn(y):  # normalised to the largest value of each row
        y = resample(sosfiltfilt(sos, y - y.mean(axis=-1, keepdims=True), axis=-1), up * n, axis=-1)[..., keep]
        return y / (np.abs(y).max(axis=-1, keepdims=True) + 1e-30)

    k = np.round((start - start[0]) / length).astype(int)
    total = w @ x / w.sum()
    several = length == 86400.0 and k[-1] + 1 >= 3 * AVERAGE
    if several:
        near = np.abs(k[:, None] - k) <= AVERAGE // 2
        x = (near * w) @ x / (near @ w)[:, None]
    image = np.full((k[-1] + 1, keep.sum()), np.nan)  # the rows without data stay blank
    image[k], stack = drawn(x), drawn(total)
    t = t[keep]
    y0, y1 = start[0], start[0] + (k[-1] + 1) * length
    width, height = 11.0, 8.0

    def make(cv, relief):
        import xarray as xr

        fig = cv.fig
        cpt = cv.cpt("ccf", colours.CORRELATION, -1, 1)
        ax = Panel((t[0], t[-1]), (y0, y1), width, height)
        middle = y0 + length * (np.arange(len(image)) + 0.5)
        grid = xr.DataArray(image, coords=dict(y=middle, x=t), dims=("y", "x"))
        fig.grdimage(grid, cmap=cpt, nan_transparent=True, **ax.at)
        for lag in (d / vel[0], d / vel[1]):
            for side in (-1, 1):
                fig.plot(x=[side * lag] * 2, y=[y0, y1], pen="0.7p,black,4_3", **ax.at)
        marks, label, _ = dates(cv, "dates", y0, y1, 8)
        ax.frame(fig, "Lag time (s)", label, y=marks)
        cv.colorbar(4, 8, 9, cmap=cpt, position="JMR+o0.35c/0c+w4c/0.28c", frame=["xa1f0.5+lNormalised amplitude"],
                    **ax.at)  # fmt: skip
        cv.at(0, height + 0.15)
        top = Panel((t[0], t[-1]), (-1.2, 1.2), width, 1.7)
        fig.plot(x=t, y=stack, pen="0.8p,black", **top.at)
        top.frame(fig, left=False, bottom=False, y="f5")
        top.title(fig, "%s, %.4g km, %s" % (name.replace("_", "\u2013"), d, style.band_text(*band, period)))
        if several:
            top.title(fig, "%d-day mean" % AVERAGE, side="R")

    return G.draw(cfg, make, step.fig("ccf_time_" + name), step.say)
