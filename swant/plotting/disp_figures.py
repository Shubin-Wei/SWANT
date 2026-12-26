"""Figures of step 3 (3_disp/figures):

fj_reference.png      the array's F-J spectrum (normalised at each frequency), its picks, the reference curve used and
                      the median of the accepted phase velocities: the check that the reference follows the
                      fundamental mode
phase_curves.png      every accepted phase-velocity curve (grey), their median with the standard deviation and the
                      reference
group_curves.png      the same for the group velocities
rejections.png        per frequency, of the pairs with a correlation: the share of accepted phase and group velocities
                      and of the values rejected, each under the first of its reasons in the order of the checks
                      (swant.dispersion.REASONS), stacked
pair_<pair>.png       three pairs (short, middle, long path): the correlation measured (symmetric component, or the
                      stronger branch with disp.branch: stronger) with the window between the fastest and slowest
                      velocity; below, as EGFAnalysisTimeFreq shows them, the group image on the
                      left (squared envelope of the measurement filters at t = dist / U) and the phase-velocity image
                      on the right (real part of a band-pass as wide as the median step of the measurement
                      frequencies, at t = dist / c and shifted by the far-field pi/4: its crests are the 2 pi branches), both in
                      the same colours, each with the accepted (black) and rejected (grey) values and the reference
                      (dashed)
Up to 1 Hz (style.PERIOD_HZ) the figures are drawn against period, otherwise against frequency.
"""

import json

import h5py
import numpy as np
from scipy.signal import butter, resample, sosfiltfilt

from .. import disp_pairs, ftan
from .. import dispersion as D
from ..signal import analytic_bank, branches, grid_step, sample_at_times
from ..step import data_dir
from . import reference_check_figure, style
from .style import plt

# colours of the rejection reasons, in the order of dispersion.REASONS without no_data
REASON_COLOURS = (
    "#5b8fc4",
    "#e39a5c",
    "#7fb5a2",
    "#e8c868",
    "#cf9ab5",
    "#4d8a5a",
    "#8577b5",
    "0.62",
    "0.82",
    "#c0504a",
    "#8c6b4a",
)
REASON_NAMES = {"path_short": "Path too short", "snr": "Low SNR", "jackknife": "Jackknife scatter"}


def read(cfg, step):
    """The files of swant disp -> (ref: the dict of swant.reference.build, m: the arrays of measurements.h5)."""
    d = cfg["disp"]
    table = np.genfromtxt(step.path("reference.csv"), delimiter=",", skip_header=1, names=True)
    points = d["fj_points"] if d["reference"] == "fj" else None
    ref = dict(c=table["c_ref_kms"], u=table["u_ref_kms"], fj_points=points)
    ref["fj_ridge"] = bool(points or d["fj_smoothness"])
    with h5py.File(step.path("fj.h5"), "r") as h:
        ref.update(freqs=h["freqs"][:], fj_c=h["c"][:], fj_image=h["image"][:], fj_picks=h["picks"][:])
        ref["fj_guides"] = json.loads(h.attrs.get("guides", "null"))
    with h5py.File(step.path("measurements.h5"), "r") as h:
        m = {k: h[k][()] for k in h}
    if m["c_ref"].ndim == 2:  # a reference per pair
        ref.update(pair_c=m["c_ref"], pair_u=m["u_ref"])
    return ref, m


def make(cfg, step):
    ref, m = read(cfg, step)
    freqs, dist, sta1, sta2 = m["freqs"], m["dist_km"], m["sta1"].astype(str), m["sta2"].astype(str)
    ok, ok_u = D.accepted(m["reason"], m["c"]), D.accepted(m["reason_u"], m["u"])
    style.apply()
    dpi = int(cfg["plots"]["dpi"])
    vrange = [float(v) for v in cfg["data"]["velocity_range_kms"]]
    love = cfg["data"]["wave"] == "love"
    with np.errstate(all="ignore"):
        med = np.array([np.median(m["c"][ok[:, k], k]) if ok[:, k].sum() else np.nan for k in range(len(freqs))])
    with step.figure("fj_reference"):
        fj_reference(ref, med, vrange, step.fig("fj_reference"), dpi, "Love phase" if love else "Phase")
    for name, v, good, label in (
        ("phase_curves", "c", ok, ("Love p" if love else "P") + "hase velocity (km/s)"),
        ("group_curves", "u", ok_u, ("Love g" if love else "G") + "roup velocity (km/s)"),
    ):
        with step.figure(name):
            curves(m[v], good, freqs, ref[v], label, step.fig(name), dpi)
    with step.figure("rejections"):
        rejections(m, ok, ok_u, freqs, step.fig("rejections"), dpi)
    n_ok = ok.sum(axis=1)
    have = np.where(n_ok >= 3)[0]
    if have.size:
        by = have[np.argsort(dist[have])]
        for f in (0.2, 0.5, 0.85):
            part = by[int(f * (by.size - 1)) : int(f * (by.size - 1)) + max(1, by.size // 10)]
            q = int(part[np.argmax(n_ok[part])])
            name = "%s_%s" % (sta1[q], sta2[q])
            with step.figure("pair_" + name):
                pair(cfg, step, q, name, float(dist[q]), freqs, ref, m, ok, ok_u, vrange, dpi)
    with step.figure("reference_check"):
        reference_check_figure.make(cfg, step)


def fj_reference(ref, med, vrange, out, dpi, label="Phase"):
    f, c, img = ref["freqs"], ref["fj_c"], ref["fj_image"]
    x = style.abscissa(f)
    Y = img / (img.max(axis=1, keepdims=True) + 1e-30)
    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    pm = ax.pcolormesh(x, c, Y.T, cmap=style.ENERGY, vmin=0, vmax=1, shading="gouraud", rasterized=True)
    points = ref.get("fj_points")
    guides = ref.get("fj_guides")
    ax.plot(
        x,
        ref["fj_picks"],
        "o",
        ms=5,
        mfc="none",
        mec="k",
        mew=1.0,
        label="F-J ridge" if ref.get("fj_ridge", points) else "F-J maximum",
    )
    if points:
        p = np.asarray(points, float)
        at = (lambda v: 1 / np.asarray(v, float)) if style.by_period(f[-1]) else np.asarray
        ax.plot(
            at(p[:, 0]),
            p[:, 1],
            "+",
            ms=11,
            mew=2.0,
            color=style.RED,
            zorder=10,
            label="Guide point" if len(p) == 1 else "Guide points",
        )
        if guides:
            snapped_active = [g for g in guides if not g["overridden"]]
            snapped_overridden = [g for g in guides if g["overridden"]]
            for g in snapped_overridden:
                xs, ys = at([g["guide_f"], g["row_f"]]), [g["guide_c"], g["peak_c"]]
                ax.plot(xs, ys, "--", color="white", lw=2.6, zorder=6.8)
                ax.plot(xs, ys, "--", color=style.RED, lw=1.3, zorder=7)
            for g in snapped_active:
                xs, ys = at([g["guide_f"], g["row_f"]]), [g["guide_c"], g["peak_c"]]
                ax.plot(xs, ys, "-", color="white", lw=3.0, zorder=6.8)
                ax.plot(xs, ys, "-", color=style.RED, lw=1.6, zorder=7)
            if snapped_active:
                ax.plot(
                    at([g["row_f"] for g in snapped_active]),
                    [g["peak_c"] for g in snapped_active],
                    "o",
                    ms=6.0,
                    mfc=style.RED,
                    mec="k",
                    mew=1.0,
                    zorder=9,
                    label="Snapped peak" if len(snapped_active) == 1 else "Snapped peaks",
                )
    ax.plot(x, ref["c"], "k-", lw=2.2, label="Reference (median of the pairs)" if "pair_c" in ref else "Reference")
    if med is not None:  # None: before swant disp (F-J check figures)
        ax.plot(x, med, "D", ms=4.5, mfc="#6a3d9a", mec="white", mew=0.5, label="Median of the accepted pairs")
    style.freq_axis(ax, f)
    ax.set_ylim(c[0], c[-1])
    ax.set_ylabel(label + " velocity (km/s)")
    ax.legend(loc="upper right", fontsize=11, frameon=True, framealpha=0.85, edgecolor="none")
    cb = fig.colorbar(pm, ax=ax, pad=0.02, ticks=[0, 0.5, 1])
    cb.set_label("Normalised F-J amplitude")
    style.save(fig, out, dpi)


def curves(v, ok, freqs, v_ref, label, out, dpi):
    """Every accepted curve (thin lines, darker where many overlap), their median and 16-84 % range and the reference;
    below, the number of pairs at each frequency."""
    from matplotlib.collections import LineCollection

    rows = np.where(ok.any(axis=1))[0]
    fig, (ax, axn) = plt.subplots(
        2, 1, figsize=(8.0, 7.0), sharex=True, gridspec_kw=dict(height_ratios=[3.2, 1], hspace=0.05)
    )
    x = style.abscissa(freqs)
    segs = [np.c_[x[ok[q]], v[q, ok[q]]] for q in rows]
    alpha = float(np.clip(40.0 / max(rows.size, 1), 0.03, 0.5))  # about 40 overlapping curves reach full grey
    ax.add_collection(LineCollection(segs, colors="0.3", linewidths=0.5, alpha=alpha, rasterized=True))
    n = ok.sum(axis=0)
    full = n >= max(5, min(50, rows.size // 20))
    with np.errstate(all="ignore"):
        pct = np.array(
            [np.percentile(v[ok[:, k], k], [16, 50, 84]) if full[k] else [np.nan] * 3 for k in range(len(freqs))]
        )
    ax.plot([], [], "-", color="0.45", lw=1.5, label="Pairs (%d)" % rows.size)
    ax.plot(x, pct[:, 1], "-", color="k", lw=2.2, zorder=6, label="Median")
    ax.plot(x, pct[:, 0], "--", color="k", lw=1.1, zorder=6, label="16\u201384 %")
    ax.plot(x, pct[:, 2], "--", color="k", lw=1.1, zorder=6)
    ax.plot(x, v_ref, "-", color=style.RED, lw=1.6, zorder=7, label="Reference")
    style.freq_axis(ax, freqs)
    axn.set_xlabel(ax.get_xlabel())
    ax.set_xlabel("")
    good = v[ok]
    if good.size:
        lo, hi = np.percentile(good, [1.0, 99.0])
        pad = 0.1 * (hi - lo)
        ax.set_ylim(lo - pad, hi + pad)
    ax.set_ylabel(label)
    ax.legend(
        loc="upper left" if style.by_period(freqs[-1]) else "upper right",
        fontsize=11,
        frameon=True,
        framealpha=0.85,
        edgecolor="none",
    )
    axn.fill_between(x, n, step="mid", color="0.75", lw=0)
    axn.step(x, n, where="mid", color="0.3", lw=1.0)
    axn.set_ylim(0, max(1, n.max()) * 1.12)
    axn.set_ylabel("Pairs")
    style.save(fig, out, dpi)


def rejections(m, ok, ok_u, f, out, dpi):
    """Shares of the accepted values and of the values rejected (first reason of each), per frequency, stacked."""
    with_data = ~(m["reason"] == D.REASONS["no_data"]).all(axis=1)
    names = [r for r in D.REASONS if r != "no_data"]
    colours = dict(zip(names, REASON_COLOURS, strict=True))
    fig, axs = plt.subplots(1, 2, figsize=(13.0, 5.0), sharey=True, gridspec_kw={"wspace": 0.06})
    shown = {"accepted": "0.3"}
    for ax, key, good, title in (
        (axs[0], "reason", ok, "(a) Phase velocity"),
        (axs[1], "reason_u", ok_u, "(b) Group velocity"),
    ):
        r = m[key][with_data]
        left = ~good[with_data]
        layers = [("accepted", good[with_data].sum(axis=0))]
        for name in names:
            first = left & ((r & D.REASONS[name]) > 0)
            left &= ~first
            if first.any():
                layers.append((name, first.sum(axis=0)))
                shown[name] = colours[name]
        share = 100 * np.array([n for _, n in layers]) / max(1, with_data.sum())
        ax.stackplot(style.abscissa(f), share, colors=[shown[n] for n, _ in layers], ec="white", lw=0.6)
        style.freq_axis(ax, f)
        ax.set_ylim(0, 100)
        ax.set_title(title, loc="left", fontsize=14, pad=8)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in shown.values()]
    fig.legend(
        handles,
        [REASON_NAMES.get(n, n.replace("_", " ").capitalize()) for n in shown],
        loc="lower center",
        ncol=5,
        fontsize=11,
        bbox_to_anchor=(0.5, 0.0),
    )
    fig.subplots_adjust(bottom=0.25)
    axs[0].set_ylabel("Share of the pairs (%)")
    style.save(fig, out, dpi)


def pair(cfg, step, q, name, dist, freqs, ref, m, ok, ok_u, vrange, dpi):
    with h5py.File(data_dir(cfg, "2_cc", "stack.h5"), "r") as h:
        x = h["ccf"][q].astype(np.float64)
        fs, maxlag = float(h.attrs["fs"]), float(h.attrs["maxlag"])
    pos, neg = branches(x[None, :], fs, maxlag)
    side = int(m["side"][q])
    sym = disp_pairs.one_sided(pos, neg, side)
    up = max(1, int(np.ceil(8 * freqs[-1] / fs)))  # 8 samples per period: enough for the linear steps of at_times
    dense = resample(sym, up * sym.shape[-1], axis=-1)
    rel = float(np.median(grid_step(freqs) / freqs))
    v = np.linspace(0.8 * vrange[0], 1.1 * vrange[1], 300)
    fine = image_freqs(freqs, dist, v[0])
    t = np.broadcast_to(dist / v, (len(fine), len(v)))
    # phase image as EGFAnalysisTimeFreq draws it: band-pass as wide as the step of the measurement frequencies, here
    # their median relative step, one width for the whole image
    a, largest = at_times(dense, up * fs, fine, np.log(2) / (rel / 2) ** 2, t)
    cimg = np.real(a * np.exp(-1j * ftan.PHI0)) / (largest + 1e-30)
    # Group image shows the first-pass envelopes on the original branch, before time isolation.
    c_ref_pair = ref.get("pair_c", ref["c"][None])[q if "pair_c" in ref else 0]
    ok_ref = np.isfinite(c_ref_pair)
    if ok_ref.any():
        c_ref_fine = np.interp(np.log(fine), np.log(freqs[ok_ref]), c_ref_pair[ok_ref])
        alphas_fine = ftan.alpha_for_freqs(dist, fine, c_ref_fine, cfg["disp"]["alpha_mode"])
    else:
        alphas_fine = ftan.alpha_of(dist)
    env = np.abs(at_times(dense, up * fs, fine, alphas_fine, t)[0])
    gimg = (env / (env.max(axis=1, keepdims=True) + 1e-30)) ** 2

    band = (freqs[0], min(freqs[-1], 0.45 * fs))
    w = sosfiltfilt(butter(4, band, btype="band", fs=fs, output="sos"), sym[0] - sym[0].mean())
    tend = min(maxlag, 1.6 * dist / vrange[0] + 2.0 / freqs[0])
    n = int(tend * fs) + 1
    w = resample(w[:n], 4 * n)  # band-limited interpolation, for drawing
    tt = np.arange(w.size) / (4 * fs)
    w /= np.abs(w).max() + 1e-30
    t1, t2 = dist / vrange[1], dist / vrange[0]
    inw = (tt >= t1) & (tt <= t2)

    fig = plt.figure(figsize=(12.0, 6.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 2.6], hspace=0.42, wspace=0.22)
    ax = fig.add_subplot(gs[0, :])
    ax.plot(tt, w, color="0.55", lw=0.9)
    ax.plot(np.where(inw, tt, np.nan), np.where(inw, w, np.nan), color="k", lw=1.2)
    for tv, vv, col in ((t1, vrange[1], style.BLUE), (t2, vrange[0], style.RED)):
        ax.axvline(tv, color=col, ls="--", lw=1.4, label="%g km/s" % vv)
    ax.set_xlim(0, tt[-1])
    ax.set_ylim(-1.15, 1.15)
    ax.set_yticks([-1, 0, 1])
    ax.set_xlabel("Lag time (s)")
    ax.set_ylabel("Amplitude")
    ax.legend(loc="upper right", ncol=2, fontsize=12)
    what = {0: "symmetric component", 1: "positive lags", -1: "negative lags"}[side]
    title = "(a) %s, %.2f km: %s%s, %s" % (
        name.replace("_", "\u2013"),
        dist,
        "transverse, " if cfg["data"]["wave"] == "love" else "",
        what,
        style.band_text(*band, style.by_period(freqs[-1])),
    )
    ax.set_title(title, loc="left", fontsize=13)
    # group velocity on the left, phase velocity on the right, both in the energy colours (as EGFAnalysisTimeFreq
    # shows them side by side); the phase image is the real part, -1 to 1
    panels = (
        (
            gimg,
            "u",
            "u_sigma",
            ok_u[q],
            ref.get("pair_u", ref["u"][None])[q if "pair_u" in ref else 0],
            "Group velocity (km/s)",
            (0, 1),
            style.ENERGY,
        ),
        (
            cimg,
            "c",
            "sigma",
            ok[q],
            ref.get("pair_c", ref["c"][None])[q if "pair_c" in ref else 0],
            "Phase velocity (km/s)",
            (-1, 1),
            style.CHANGE,
        ),
    )
    x = style.abscissa(freqs)
    for k, (img, key, sigma, good, r, label, lim, cmap) in enumerate(panels):
        ax = fig.add_subplot(gs[1, k])
        pm = _image(ax, img.T if style.abscissa(fine)[0] < style.abscissa(fine)[-1] else img[::-1].T, lim, cmap)
        ax.plot(x, r, color="w", lw=2.8, alpha=0.8)
        ax.plot(x, r, "--", color="0.1", lw=1.3, label="Reference")
        val = m[key][q]
        bad = ~good & np.isfinite(val)
        ax.plot(x[bad], val[bad], "x", color="0.4", ms=5, mew=1.0, label="Rejected")
        err = np.nan_to_num(m[sigma][q][good])
        ax.errorbar(
            x[good], val[good], yerr=err, fmt="o", ms=5, color="k", mec="white", mew=0.5, capsize=0, label="Accepted"
        )
        style.freq_axis(ax, freqs, top=False)
        ax.set_xlim(x.min(), x.max())
        ax.set_ylim(v[0], v[-1])
        ax.set_ylabel(label)
        ax.set_title("(%s)" % "bc"[k], loc="left", fontsize=13)
        if k == 0:
            ax.legend(loc="upper right", fontsize=11, frameon=True, framealpha=0.85, edgecolor="none")
        cb = fig.colorbar(pm, ax=ax, pad=0.02, ticks=[lim[0], 0, lim[1]] if lim[0] < 0 else [0, 0.5, 1])
        cb.set_label("Real part" if lim[0] < 0 else "Squared envelope")
    style.save(fig, step.fig("pair_" + name), dpi)


def at_times(x, fs, freqs, alpha, times):
    """The signal x [1, nt] in the Gaussian filters of analytic_bank at the times [nfreq, m], and the largest envelope of
    each filter [nfreq, 1].  Linear interpolation of the slowly varying signal that is left without the oscillation at
    the filter's frequency."""
    a = analytic_bank(x, fs, freqs, alpha)[0]
    largest = np.abs(a).max(axis=1, keepdims=True)
    turn = 2j * np.pi * freqs[:, None]
    a *= np.exp(-turn / fs * np.arange(a.shape[1]))
    return sample_at_times(a, fs, times) * np.exp(turn * times), largest


def _image(ax, img, lim, cmap):
    """An image [velocity, abscissa] whose first and last columns and rows lie on the edges of the axes.  Its columns
    are equally spaced on the logarithmic axis, so that it is drawn in the coordinates of the axes as a picture, with
    bilinear interpolation; pcolormesh would draw two triangles or more for each of its 10^5-10^6 cells."""
    dy, dx = (0.5 / (n - 1) for n in img.shape)
    return ax.imshow(
        img,
        origin="lower",
        extent=(-dx, 1 + dx, -dy, 1 + dy),
        transform=ax.transAxes,
        aspect="auto",
        interpolation="bilinear",
        cmap=cmap,
        vmin=lim[0],
        vmax=lim[1],
    )


def image_freqs(freqs, dist, v_slow, max_n=1500):
    """Frequencies of an image column by column: the phase dist f / c changes by at most 1/8 cycle between columns
    at the slowest velocity, so that the branches are drawn without aliasing."""
    dlnf = v_slow / (8.0 * dist * freqs[-1])
    n = int(min(max_n, max(len(freqs), np.ceil(np.log(freqs[-1] / freqs[0]) / dlnf) + 1)))
    return np.geomspace(freqs[0], freqs[-1], n)
