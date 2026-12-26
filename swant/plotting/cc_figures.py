"""Figures of step 2 (2_cc/figures):

ccf_spectrum.png    median amplitude spectrum of all pairs with data, running median background, detected lines
                    and suggested notch bands; when notched, also the final spectrum and applied stopbands.
ccf_sections.png    the stacked correlations against distance in sub-bands of the correlation band, side by side
                    ((a), (b), ... as report figures of record sections show them), with edges at periods on the 1-2-5
                    sequence (... 0.5, 1, 2, 5, 10 s), all periods below SHORT_S (0.5 s) in one band (a correlation
                    band edge off the sequence runs to the next value, a piece narrower than a factor 1.5 is left out;
                    a filtered trace of a narrower period range is close to a single period): labelled with
                    frequencies and periods.  All panels show the same distances, 0 to the longest pair.  At most
                    MAX_TRACES pairs: every pair is a line at its own distance, as in the distance plots of MSNoise and
                    SeisMIC (sect_plot_dist) and in Jiang et al. (2023, G3, fig. 2; about 100 pairs) and Acevedo et al.
                    (2022, Solid Earth, fig. 3).  More pairs: an image of the traces averaged in distance bins, as
                    plot_all_moveout of NoisePy, Taylor et al. (2019, Solid Earth, fig. 2: 200 bins) and Jiang & Denolle
                    (2022, JGR, fig. 3: 80 bins); the bin is the longest distance / 100 rounded down to 1-2-5 (100 to
                    250 bins); bins without a pair are white.  Each pair is normalised to its largest value, the image
                    divided by its 98th percentile and clipped to +-1 (red-white-blue).  Lags of each band to PERIODS
                    periods of its lowest frequency, but at least to the arrival at the longest distance of the
                    geometric mean of the two velocities below, so that the moveout stays in the panel, and at most to
                    1.1 x that of the slowest; rounded up to geo.ROUND (at most cc.maxlag_s).
                    Dashed lines: the fastest and slowest velocity of data.velocity_range_kms.  Surface waves appear
                    as a moveout between them, on both sides when the noise comes from all directions.
ccf_time_<pair>.png three pairs (short, middle, long path) in the middle sub-band: the stack with its signal
                    window (between the two velocities, grey) and noise window (blue), below it the sub-stacks against
                    calendar time, each normalised to its largest value, blank where the pair has no data (a stable
                    arrival means a stable correlation; a sub-stack that differs points at a problem of a station on
                    that day or at a strong local source).
noise_direction.png where the noise comes from: the beam power of the correlations (swant.beam) per sub-band against
                    azimuth (north up, clockwise) and horizontal slowness, in dB below its largest value, as in
                    Cheng et al. (2021, fig. 3).  Surface waves lie on a ring at their slowness; an evenly coloured
                    ring means noise from all directions.  A line array cannot tell the two sides of the line apart
                    (the figure is symmetric about it).  Not drawn for Love waves: the transverse direction differs
                    from pair to pair, so that the correlations are not those of one record per station.
                    Not drawn for correlations read from files (correlations.folder), which have no sub-stacks.
With data.wave: love every figure shows the transverse-transverse correlations (ccf of stack.h5).
Up to 1 Hz (style.PERIOD_HZ) the bands are named, and the spectrum drawn, by period, otherwise by frequency.
In ccf_time_*.png the lag axis ends a little after the slowest velocity reaches the pair's distance.
"""

import json
import math
import os

import h5py
import numpy as np
from matplotlib import dates as mdates
from matplotlib.patheffects import withStroke
from matplotlib.ticker import FuncFormatter, MaxNLocator
from scipy.signal import butter, resample, sosfiltfilt

from .. import beam
from ..disp_pairs import branch_snr
from ..geo import ROUND, nice_number
from ..signal import branches
from . import convention_figure, style
from .style import plt

CHUNK = 2000  # pairs read and filtered at a time
STEPS = (1.0, 2.0, 5.0)
MAX_TRACES = 200  # pairs drawn one by one; more are averaged in distance bins (display choice)
TRACE = 0.015  # largest amplitude of a trace, as a share of the longest distance (display choice)
SHORT_S = 0.5  # periods below this go into one band
PERIODS = 20  # lag shown: about this many periods of a band's lowest frequency (display choice)
SIGNAL, NOISE = "0.8", "#cfe3f5"  # signal and noise windows
DB = 12.0  # range of the beam power shown (dB below the largest)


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


def _edges(x):
    e = np.empty(len(x) + 1)
    e[1:-1] = 0.5 * (x[:-1] + x[1:])
    e[0], e[-1] = x[0] - 0.5 * (x[1] - x[0]), x[-1] + 0.5 * (x[-1] - x[-2])
    return e


def _fmt_period(t):
    return "%g" % float("%.2g" % t)


def spectrum_figure(h, step, fmin, fmax, dpi):
    """Show the original diagnostic spectrum and the actual filtered spectrum on the same amplitude scale."""
    if "spectrum" not in h:  # a stack of an earlier version: run swant cc again for this figure
        return
    spec = h["spectrum"]
    f, med, bg, lines = (spec[key][:] for key in ("frequency_hz", "median_before", "background", "lines"))
    notches = json.loads(h.attrs.get("notches_hz", "[]"))
    after = spec["median_after"][:] if notches else None

    fig, ax = plt.subplots(figsize=(9, 4))
    show = (f >= fmin) & (f <= fmax)
    period = style.by_period(fmax)
    x = style.abscissa(f[show])
    at = lambda fc: 1 / fc if period else fc  # noqa: E731
    ax.plot(x, med[show], color="0.2", lw=1.1, label="Before notches" if notches else "Median amplitude")
    ax.plot(x, bg[show], color="0.5", ls="--", lw=1.1, label="Background")
    if notches:
        ax.plot(x, after[show], color=style.BLUE, lw=1.0, label="After notches")
    for i, (fc, hw, _) in enumerate(lines):
        ax.axvspan(
            at(fc - hw), at(fc + hw), color=style.RED, alpha=0.15, lw=0, label="Suggested stopband" if i == 0 else None
        )
        ax.plot(
            at(fc),
            med[np.argmin(np.abs(f - fc))],
            "v",
            color=style.RED,
            ms=5,
            label="Detected line" if i == 0 else None,
        )
    for i, (fc, hw) in enumerate(notches):
        ax.axvspan(
            at(fc - hw),
            at(fc + hw),
            facecolor="none",
            edgecolor=style.BLUE,
            hatch="///",
            lw=0.9,
            label="Applied stopband" if i == 0 else None,
        )
    if period:
        style.freq_axis(ax, f[show])
    else:
        ax.set_xlabel("Frequency (Hz)")
    ax.set_xlim(*sorted((at(fmin), at(fmax))))
    ax.set_yscale("log")
    # the band edges and the zeros of a notch off the scale
    ax.set_ylim(0.3 * np.percentile(med[show], 10), 3 * med[show].max())
    ax.set_ylabel("Median FFT amplitude")
    ax.legend(loc="lower center", ncol=3, fontsize=11, frameon=True, framealpha=0.9, edgecolor="none")
    style.save(fig, step.fig("ccf_spectrum"), dpi)


def make(cfg, step):
    style.apply()
    dpi = int(cfg["plots"]["dpi"])
    if cfg["correlations"]["folder"]:
        with step.figure("phase_convention"):
            convention_figure.make(cfg, step)
    with h5py.File(step.path("stack.h5"), "r") as h:
        fs, maxlag = float(h.attrs["fs"]), float(h.attrs["maxlag"])
        fmin, fmax = float(h.attrs["fmin"]), float(h.attrs["fmax"])
        cnt, dist, has_days = h["count"][:], h["dist_km"][:], h["days"].size > 0
        idx = np.where(cnt > 0)[0]
        if idx.size:
            with step.figure("ccf_spectrum"):
                spectrum_figure(h, step, fmin, fmax, dpi)
        if idx.size < 2:
            return
        names = ["%s_%s" % (a.decode(), b.decode()) for a, b in zip(h["sta1"][:], h["sta2"][:])]
        xy = np.c_[np.r_[h["lon1"][:], h["lon2"][:]], np.r_[h["lat1"][:], h["lat2"][:]]]
        v_slow, v_fast = (float(v) for v in cfg["data"]["velocity_range_kms"])
        dmax = float(dist[idx].max())
        nlag = h["ccf"].shape[1]
        lag = (np.arange(nlag) - nlag // 2) / fs
        order = idx[np.argsort(dist[idx])]
        single = order.size <= MAX_TRACES
        if single:  # a row of the section per pair, at its distance
            width, at, row = None, dist[order], np.arange(order.size)
        else:  # a row per distance bin
            width = bin_width(dmax)
            row = np.floor(dist[order] / width).astype(int)
            at = width * (np.arange(row[-1] + 1) + 0.5)
        step.say(
            "  distances to %.3g km, %s"
            % (dmax, "every pair a trace" if single else "averaged in bins of %g km" % width)
        )
        view = {}  # band -> (samples drawn per sample, lags, those kept)
        for b in bands(fmin, fmax):
            tm = window(b, dmax, (v_fast, v_slow), maxlag)
            up = max(1, math.ceil(12 * b[1] / fs)) if single else 1  # band-limited interpolation, for drawing lines
            t = lag[0] + np.arange(up * nlag) / (up * fs)
            view[b] = (up, t, np.abs(t) <= tm * (1 + 1e-9))
            step.say("  %g-%g Hz (%s-%s s): lags to %g s" % (*b, _fmt_period(1 / b[1]), _fmt_period(1 / b[0]), tm))
        bs = list(view)
        # signal-to-noise ratio of the branches: pairs whose signal window is clear of zero lag and ends inside the lag window
        dlim = {
            b: (float(cfg["disp"]["min_wavelengths"]) * v_fast / math.sqrt(b[0] * b[1]), v_slow * maxlag) for b in bs
        }
        snr = {b: ([], []) for b in bs}
        acc = {b: np.zeros((at.size, keep.sum())) for b, (_, _, keep) in view.items()}
        for c0 in range(0, order.size, CHUNK):
            sel, rows = order[c0 : c0 + CHUNK], row[c0 : c0 + CHUNK]
            up_order = np.argsort(sel)  # h5py reads in increasing order
            sel, rows = sel[up_order], rows[up_order]
            x = h["ccf"][sel].astype(np.float64)
            x -= x.mean(axis=1, keepdims=True)
            d = dist[sel]
            for b, (up, _, keep) in view.items():
                y = sosfiltfilt(_sos(fs, b), x, axis=1)
                n = (d >= dlim[b][0]) & (d <= dlim[b][1])
                if n.any():
                    sp, sn = branch_snr(*branches(y[n], fs, maxlag), d[n], fs, (v_fast, v_slow), b[0])
                    snr[b][0].append(sp)
                    snr[b][1].append(sn)
                y = (resample(y, up * nlag, axis=1) if up > 1 else y)[:, keep]
                np.add.at(acc[b], rows, y / (np.abs(y).max(axis=1, keepdims=True) + 1e-30))
    with step.figure("ccf_sections"):
        sections(
            [(acc[b], t[keep], b) for b, (_, t, keep) in view.items()],
            at,
            width,
            dmax,
            (v_fast, v_slow),
            style.by_period(fmax),
            step.fig("ccf_sections"),
            dpi,
            "Transverse component. " if cfg["data"]["wave"] == "love" else "",
        )
    branch_log(
        step,
        {b: [np.concatenate(v) if v else np.zeros(0) for v in snr[b]] for b in bs},
        dlim,
        float(cfg["disp"]["snr_min"]),
    )
    if (
        cfg["data"]["array"] == "areal" and cfg["data"]["wave"] == "rayleigh"
    ):  # a line resolves only the slowness along it
        with step.figure("noise_direction"):
            noise_direction(step, beam.bands_power(step.path("stack.h5"), idx, bs, v_slow), v_fast, dpi)
    if not has_days:  # correlations read from files
        return
    mid = bs[len(bs) // 2]
    q = idx[np.argsort(dist[idx])]
    best = cnt[q] >= 0.8 * cnt[q].max()  # among the pairs recorded about as long as the best ones
    picks = []
    for f in (0.25, 0.5, 0.9):
        target = dist[q][int(f * (q.size - 1))]
        cand = q[best] if best.any() else q
        p = int(cand[np.argmin(np.abs(dist[cand] - target))])
        if p not in picks:
            picks.append(p)
    for p in picks:
        with step.figure("ccf_time_" + names[p]):
            sub_stacks(
                step, p, names[p], float(dist[p]), xy, fs, maxlag, mid, (v_fast, v_slow), style.by_period(fmax), dpi
            )


def sections(panels, at, width, dmax, vel, period, out, dpi, note=""):
    """Record sections side by side; panels: (sums of the traces per row, lags, band), the rows at the distances at:
    single pairs drawn as lines (width None) or bins width km wide drawn as an image; note: text before that of the
    dashed lines."""
    n = len(panels)
    fig, axs = plt.subplots(
        1,
        n,
        figsize=(3.3 * n + 0.9, 5.6),
        sharey=True,
        squeeze=False,
        layout="constrained",
        gridspec_kw=dict(wspace=0.04),
    )
    top = (1 + 2 * TRACE) * dmax if width is None else dmax
    for k, (ax, (a, t, band)) in enumerate(zip(axs[0], panels)):
        img = a / (np.abs(a).max(axis=1, keepdims=True) + 1e-30)
        if width is None:
            ax.plot(t, (at[:, None] + TRACE * dmax * img).T, c=style.INK, lw=0.35, rasterized=True)
        else:
            img /= np.percentile(np.abs(img[img.any(axis=1)]), 98)
            im = ax.imshow(
                np.clip(img, -1, 1),
                aspect="auto",
                origin="lower",
                cmap=style.CHANGE,
                vmin=-1,
                vmax=1,
                extent=(t[0], t[-1], 0, width * at.size),
                interpolation="bilinear",
                rasterized=True,
            )
        for v in vel:
            for sgn in (-1, 1):
                ax.plot([0, sgn * top / v], [0, top], ls="--", c="k" if width else style.RED, lw=0.9 if width else 1.2)
        ax.set_xlim(t[0], t[-1])
        ax.set_ylim(0, top)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 5, 10], symmetric=True, prune="both"))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: ("%g" % x).replace("-", "\u2212")))
        ax.set_xlabel("Lag time (s)")
        ax.set_title("(%s) %s" % (chr(ord("a") + k), style.band_text(*band, period)), loc="left", fontsize=13)
    axs[0, 0].set_ylabel("Distance (km)")
    if width:
        fig.colorbar(im, ax=axs, ticks=[-1, 0, 1], aspect=30, pad=0.01).set_label("Normalised amplitude")
    fig.supxlabel("%sDashed lines: %g and %g km/s" % (note, *vel), fontsize=12)
    style.save(fig, out, dpi)


def branch_log(step, data, dlim, snr_min):
    """Log, per band {band: (snr_pos, snr_neg)}, the fraction of pairs passing snr_min on both branches and on one
    (one-sided noise), and the bands with no pair within their distances dlim {band: (km, km)}."""
    for b, (sp, sn) in data.items():
        n = sp.size
        if not n:
            step.say(
                "  branches %g-%g Hz: no pair %.3g-%.3g km long (signal window clear of zero lag: "
                "disp.min_wavelengths wavelengths at the fastest velocity; inside cc.maxlag_s)" % (*b, *dlim[b])
            )
            continue
        both, one = int(((sp >= snr_min) & (sn >= snr_min)).sum()), int(((sp >= snr_min) ^ (sn >= snr_min)).sum())
        step.say(
            "  branches %g-%g Hz: SNR >= %g (disp.snr_min): both branches %d/%d (%.1f %%), one branch %d/%d (%.1f %%)"
            % (*b, snr_min, both, n, 100.0 * both / n, one, n, 100.0 * one / n)
        )


def noise_direction(step, beams, v_fast, dpi):
    """Beam power of {band: (slowness, power [slowness, beam.AZIMUTHS], lobe width)}: azimuth the noise comes from
    (north up, clockwise), radius the slowness, dB below the largest value of the band.  All bands share the radius, 1.5
    times the largest slowness of a maximum: a band with its maximum near zero slowness (steep body waves, or a signal
    common to the stations) then still shows the slownesses of its surface waves.  A maximum faster than v_fast, the
    fastest phase velocity expected, by more than half the width of the main lobe (the beam resolves no less) is told not
    to be a surface wave, in the log and under the panel."""
    period = style.by_period(max(b[1] for b in beams))
    nc = min(4, len(beams)) if len(beams) != 4 else 2
    nr = math.ceil(len(beams) / nc)
    fig, axs = plt.subplots(
        nr, nc, figsize=(3.9 * nc + 0.9, 4.2 * nr), subplot_kw={"projection": "polar"}, squeeze=False
    )
    fig.subplots_adjust(left=0.05, right=1 - 1.2 / fig.get_figwidth(), bottom=0.05, top=0.92, wspace=0.28, hspace=0.32)
    az = np.radians(np.r_[beam.AZIMUTHS, 360.0])
    peak = max(s[np.argmax(q.max(axis=1))] for s, q, _ in beams.values())
    top = min(min(s[-1] for s, _, _ in beams.values()), nice_number(1.5 * peak, "up", STEPS) if peak else np.inf)
    for ax in axs.flat[len(beams) :]:
        ax.remove()
    for k, (b, (s, power, width)) in enumerate(beams.items()):
        ax = axs.flat[k]
        i, j = np.unravel_index(int(np.argmax(power)), power.shape)
        fast = s[i] + 0.5 * width < 1 / v_fast
        step.say(
            "  noise direction %g-%g Hz: largest beam power from azimuth %g deg, slowness %.3g s/km (%.3g km/s)%s"
            % (
                *b,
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
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        pm = ax.pcolormesh(
            az, s, np.c_[db, db[:, :1]], cmap=style.ENERGY, vmin=-DB, vmax=0, shading="gouraud", rasterized=True
        )
        ax.set_rlim(0, top)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 5, 10], prune="both"))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % round(v, 6)))
        ax.set_rlabel_position(22.5 + 45 * ((beam.AZIMUTHS[j] + 180) % 360 // 45))  # away from the largest power
        ax.tick_params(axis="y", labelsize=11)
        for label in ax.get_yticklabels():
            label.set_path_effects([withStroke(linewidth=2.5, foreground="white")])
        ax.set_thetagrids(range(0, 360, 45), ["N", "", "E", "", "S", "", "W", ""])
        ax.tick_params(axis="x", pad=1)
        ax.grid(color="0.35", lw=0.5, alpha=0.7)
        ax.set_title("(%s) %s" % (chr(ord("a") + k), style.band_text(*b, period)), fontsize=14, pad=8)
        if fast:
            ax.text(
                0.5, -0.1, "Maximum: not a surface wave", transform=ax.transAxes, ha="center", va="top", fontsize=11
            )
    height = min(0.7, 3.4 / fig.get_figheight())
    cax = fig.add_axes([1 - 0.85 / fig.get_figwidth(), 0.5 - height / 2, 0.16 / fig.get_figwidth(), height])
    cb = fig.colorbar(pm, cax=cax, ticks=np.arange(-DB, 1, 3))
    cb.set_label("Beam power (dB)")
    style.save(fig, step.fig("noise_direction"), dpi)


def _pair_rows(step, p):
    """Sub-stacks of pair p in time order -> (rows, segment counts, start times (matplotlib days), length (days))."""
    rows, w, start, length = [], [], [], 1.0
    for f in sorted(f for f in os.listdir(step.path("days")) if f.endswith(".h5")):
        with h5py.File(step.path("days", f), "r") as h:
            gp = h["pair"][:]
            k = np.searchsorted(gp, p)
            if k >= gp.size or gp[k] != p:
                continue
            ns = h["count"].shape[0]
            length = 1.0 / ns
            for s in range(ns):
                n = h["count"][s, k]
                if n > 0:
                    rows.append(h["ccf"][s, k].astype(np.float64))
                    w.append(float(n))
                    start.append(mdates.datestr2num(f[:-3]) + s / ns)
    return np.array(rows), np.array(w), np.array(start), length


def sub_stacks(step, p, name, d, xy, fs, maxlag, band, vel, period, dpi):
    X, W, start, length = _pair_rows(step, p)
    n = len(X)
    if n < 2:
        return
    from ..spectral_lines import apply_notches

    with h5py.File(step.path("stack.h5"), "r") as h:  # the notches of the stack (cc.notch_hz) on its sub-stacks
        X = apply_notches(X, fs, json.loads(h.attrs["notches_hz"]))
    v_fast, v_slow = vel
    lag = (np.arange(X.shape[1]) - X.shape[1] // 2) / fs
    sos = _sos(fs, band)
    filt = lambda x: sosfiltfilt(sos, x - x.mean(axis=-1, keepdims=True), axis=-1)  # noqa: E731
    XF, stack = filt(X), filt(W @ X / W.sum())
    s0, s1 = d / v_fast, d / v_slow
    n0 = s1 + 2.0 / band[0]
    tmax = lag_window(max(d, 1e-3), v_slow, maxlag, extra=1.6)
    tmax = max(tmax, min(maxlag, n0 + 2.0 / band[0]))
    up = max(1, math.ceil(12 * band[1] / fs))  # band-limited interpolation, for drawing
    fine = lambda y: resample(y, up * y.shape[-1], axis=-1)  # noqa: E731
    t = lag[0] + np.arange(up * lag.size) / (up * fs)
    m = np.abs(t) <= tmax

    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(7.5, 6.5), sharex=True, gridspec_kw=dict(height_ratios=[1, 4], hspace=0.04)
    )
    st = fine(stack)[m]
    ax0.plot(t[m], st / (np.abs(st).max() + 1e-30), "k-", lw=1.1)
    for sgn in (-1, 1):
        ax0.axvspan(sgn * s0, sgn * s1, color=SIGNAL, lw=0, zorder=0)
        if n0 < tmax:
            ax0.axvspan(sgn * n0, sgn * tmax, color=NOISE, lw=0, zorder=0)
        for v in (s0, s1):
            ax1.axvline(sgn * v, color="k", ls=(0, (5, 3)), lw=0.8)
    ax0.set_ylim(-1.2, 1.2)
    ax0.set_yticks([])
    ax0.tick_params(labelbottom=False)
    ax0.set_title(
        "%s, %.4g km, %s" % (name.replace("_", "\u2013"), d, style.band_text(*band, period)),
        loc="left",
        fontsize=13,
    )

    # one row per sub-stack interval from the first to the last: those without data stay blank
    k = np.round((start - start[0]) / length).astype(int)
    img = np.full((k[-1] + 1, int(m.sum())), np.nan)
    img[k] = fine(XF)[:, m]
    img /= np.nanmax(np.abs(img), axis=1, keepdims=True, initial=1e-30)
    y0, y1 = start[0], start[0] + (k[-1] + 1) * length
    ax1.imshow(
        img,
        aspect="auto",
        cmap=style.CHANGE,
        vmin=-1,
        vmax=1,
        extent=(t[m][0], t[m][-1], y1, y0),
        interpolation="bilinear",
        interpolation_stage="data",
        rasterized=True,
    )
    ax1.yaxis.set_major_locator(mdates.AutoDateLocator(minticks=3, maxticks=9))
    ax1.yaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d" if y1 - y0 > 4 else "%m-%d %H:%M"))
    ax1.tick_params(axis="y", labelsize=11)
    ax1.set_xlabel("Lag time (s)")
    ax1.set_xlim(-tmax, tmax)
    ax1.set_ylim(y1, y0)
    ax1.xaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))
    ax1.xaxis.set_major_formatter(FuncFormatter(lambda x, _: ("%g" % x).replace("-", "\u2212")))

    style.save(fig, step.fig("ccf_time_" + name), dpi)
