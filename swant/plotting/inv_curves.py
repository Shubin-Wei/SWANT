"""Figures of the inversion that are curves: start_model, residuals (4_inv), lcurve (5_lcurve), starts (5_starts)."""

import os

import numpy as np

from .. import geo
from ..inversion.project import VS
from . import style
from .style import plt


def start_model(step, dpi, vs_name="Vs"):
    z, vs = np.loadtxt(step.path("start_model.csv"), delimiter=",", skiprows=1, unpack=True)
    fit = step.path("start_fit.csv")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(8.6, 5.0), gridspec_kw=dict(width_ratios=[1.45, 1], wspace=0.28))
    if os.path.exists(fit):
        from ..inversion.run import read_table

        a = read_table(fit, ("velocity",))
        f = 1 / a["period_s"]
        x = style.abscissa(f)
        for kind, ls, face in (("phase", "-", "k"), ("group", "--", "white")):
            m = a["velocity"] == kind
            if m.any():
                pred = a["v_start_model_kms"][m]
                fin = np.isfinite(pred)
                ax.plot(*_smooth(x[m][fin], pred[fin]), color=style.RED, lw=2.0, ls=ls, label="Starting model, " + kind)
                ax.plot(x[m], a["v_average_kms"][m], "o", color="k", mfc=face, ms=6, label="Measured, " + kind)
        ax.legend()
        style.freq_axis(ax, f, top=False)
    ax.set_ylabel("Velocity (km/s)")
    ax.set_title("(a) Average dispersion", loc="left", fontsize=13)
    q = np.loadtxt(step.path("vs_model.csv"), delimiter=",", skiprows=1)
    q = q[q[:, 5] > 0]  # nodes with data
    depths = np.array([d for d in np.unique(q[:, 2]) if d < z[-1]])
    if depths.size:
        lo, mid, hi = np.array([np.percentile(q[q[:, 2] == d, 3], [16, 50, 84]) for d in depths]).T
        bx.fill_betweenx(depths, lo, hi, color="0.85", lw=0, label="Final, 16\u201384 %")
        bx.plot(mid, depths, "k-", lw=1.8, label="Final, median")
    bx.plot(vs, z, "-", color=style.RED, lw=2.0, label="Starting")
    bx.set_ylim(depths[-1] if depths.size else z[-1], 0)
    bx.set_xlabel("%s (km/s)" % vs_name)
    bx.set_ylabel("Depth (km)")
    bx.set_title("(b) %s" % vs_name, loc="left", fontsize=13)
    bx.legend(loc="lower left", fontsize=11)
    style.save(fig, step.fig("start_model"), dpi)


def _smooth(x, y):
    """A smooth monotone curve through points on a logarithmic x axis, for drawing."""
    from scipy.interpolate import PchipInterpolator

    if len(x) < 3:
        return x, y
    i = np.argsort(x)
    t = np.linspace(np.log(x[i[0]]), np.log(x[i[-1]]), 200)
    return np.exp(t), PchipInterpolator(np.log(x[i]), y[i])(t)


def lcurve(cfg, step):
    """The L-curve: rms roughness against rms residual (lcurve.csv) on logarithmic axes, each point labelled with its
    weight, the corner marked, the points off the trade-off (left out of the corner search) grey."""
    from ..inversion.lcurve import corner, dominated

    a = np.loadtxt(step.path("lcurve.csv"), delimiter=",", skiprows=1, ndmin=2)
    k, off = corner(a[:, 4]), dominated(a[:, 1], a[:, 2])
    style.apply()
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.loglog(100 * a[:, 1], 100 * a[:, 2], "-", color="0.6", lw=1.0)
    ax.loglog(100 * a[~off, 1], 100 * a[~off, 2], "-o", color="k", ms=5, lw=1.2)
    if off.any():
        ax.loglog(100 * a[off, 1], 100 * a[off, 2], "o", color="0.6", ms=5, label="not converged (left out)")
    for w, x, y in zip(a[:, 0], 100 * a[:, 1], 100 * a[:, 2]):
        ax.annotate("%g" % w, (x, y), xytext=(6, 4), textcoords="offset points", fontsize=11)
    if k is not None:
        ax.loglog(100 * a[k, 1], 100 * a[k, 2], "o", ms=11, mfc="none", mec=style.RED, mew=1.8, label="corner")
    if k is not None or off.any():
        # Reserve space below the x label, away from the curve and its weight labels.
        fig.set_figheight(5.0)
        fig.subplots_adjust(bottom=0.23)
        fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.025))
    ax.margins(x=0.15, y=0.1)  # the labels of the end points inside the frame
    style.plain_log(ax.xaxis)
    style.plain_log(ax.yaxis)
    ax.set_xlabel("rms relative travel-time residual of the final model (%)")
    ax.set_ylabel("rms relative roughness of the model (%)")
    ax.set_title("L-curve of inv.weight", loc="left", fontsize=13)
    style.save(fig, step.fig("lcurve"), int(cfg["plots"]["dpi"]))


def residuals(pdir, out, dpi):
    from ..inversion.run import kept_both

    first = np.loadtxt(os.path.join(pdir, "residualFirst.dat"), ndmin=2)
    last = np.loadtxt(os.path.join(pdir, "residualLast.dat"), ndmin=2)
    both = kept_both(first, last)  # the same travel times for both models
    r0, r1 = (first[:, 2] - first[:, 1])[both], (last[:, 2] - last[:, 1])[both]
    k, unit, fmt = (1.0, "s", "%.2f") if r0.size and np.sqrt(np.mean(r0**2)) >= 1.0 else (1e3, "ms", "%.1f")
    r0, r1 = k * r0, k * r1
    lim = np.percentile(np.abs(np.r_[r0, r1]), 99.5) if r0.size else 1.0
    bins = np.linspace(-lim, lim, 61)
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    rms0 = float(np.sqrt(np.mean(r0**2))) if r0.size else 0.0
    rms1 = float(np.sqrt(np.mean(r1**2))) if r1.size else 0.0
    vr = 100.0 * (1.0 - (rms1 / rms0) ** 2) if rms0 > 0 else 0.0
    ax.hist(r0, bins, color="0.75", ec="white", lw=0.3, label="Starting model, rms %s %s" % (fmt % rms0, unit))
    ax.hist(r1, bins, histtype="step", color="k", lw=1.5, label="Final model, rms %s %s" % (fmt % rms1, unit))
    ax.set_xlabel("Observed \u2212 predicted travel time (%s)" % unit)
    ax.set_ylabel("Number of travel times")
    ax.set_title("Variance reduction %.0f %%" % vr, loc="right", fontsize=12)
    ax.set_ylim(0, 1.3 * ax.get_ylim()[1])  # room for the legend above the histograms
    ax.legend(loc="upper left")
    style.save(fig, out, dpi)


def _clean_period(t, steps):
    return abs(t / geo.nice_number(t, "nearest", steps) - 1) < 1e-3


def starts(cfg, step):
    t = np.genfromtxt(step.path("starts.csv"), delimiter=",", names=True, ndmin=1)
    change = 100 * (t["start_faster_kms"].sum() / t["start_own_kms"].sum() - 1)
    vs = "%s (km/s)" % VS[cfg["data"]["wave"]]
    style.apply()
    fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(11, 5), sharey=True, layout="constrained")
    for name, label, look in (
        ("linear", "Linear", dict(color="0.5", ls="--")),
        ("faster", "%.3g %% faster" % change, dict(color=style.BLUE)),
        ("slower", "%.3g %% slower" % change, dict(color=style.RED)),
        ("own", "Of swant inv", dict(color="k")),
    ):
        for a, when in ((ax, "start"), (bx, "final")):
            a.plot(t["%s_%s_kms" % (when, name)], t["depth_km"], lw=1.8, label=label, **look)
    v = np.array([t[n] for n in t.dtype.names if n.endswith("_kms")])
    margin = 0.05 * np.ptp(v)
    for a, title in ((ax, "(a) Starting models"), (bx, "(b) Final models, mean at each depth")):
        a.set_xlim(v.min() - margin, v.max() + margin)  # the same for both: how far they come together
        a.set_xlabel(vs)
        a.set_title(title, loc="left", fontsize=13)
    ax.legend(loc="lower left")
    cx.plot(t["start_spread_percent"], t["depth_km"], "o--", color="0.5", ms=5, clip_on=False, label="Starting")
    cx.plot(t["final_spread_percent"], t["depth_km"], "o-", color="k", ms=5, clip_on=False, label="Final")
    cx.set_xlim(left=0)
    cx.set_xlabel("Standard deviation of the four (%)")
    cx.set_title("(c) Difference", loc="left", fontsize=13)
    cx.legend()
    ax.set_ylabel("Depth (km)")
    ax.set_ylim(t["depth_km"].max(), 0)
    style.save(fig, step.fig("starts"), int(cfg["plots"]["dpi"]))
