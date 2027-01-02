"""Figures of the inversion that are curves:

vs_model_1d.png  (4_inv) Vs against depth: the starting model (grey, dashed), the median of the final model over the nodes
                 with data (black) and the final model below each of these nodes (coloured lines, PROFILES of them at
                 most; the colour is the mean distance of the profile from the median, blue near to red far).  The
                 coloured lines are places of one model, not candidates of a random search.  Layers between the depth nodes
                 with the mean velocity of the two, as the inversion computes with
residuals.png    (4_inv) travel-time residuals of all periods, observed - predicted, for the starting model (grey) and the
                 final one (red), of the travel times kept for both, with their means and standard deviations
lcurve.png       (5_lcurve) rms roughness against rms residual of the final model for every weight of swant lcurve; red:
                 the corner (none when no bend is sharp enough); above: inv.weight, the one of swant inv
starts.png       (5_starts) the starting models of swant starts (left) and the mean of the final model of each at every
                 depth (right), as in Hou et al. (2023) and Xie et al. (2021, fig. 12)
"""

import os

import numpy as np

from .. import geo
from ..inversion.lcurve import corner
from ..inversion.project import VS
from . import colours
from . import gmt as G
from .axes import Panel, legend, line, symbol

PROFILES = 400  # drawn at most


def _clean_period(t, steps):
    return abs(t / geo.nice_number(t, "nearest", steps) - 1) < 1e-3


def _layers(z, v):
    """The nodes (z, v) as layers -> (velocities, depths) of a line."""
    return np.repeat(0.5 * (v[1:] + v[:-1]), 2), np.repeat(z, 2)[1:-1]


def start_model(step, dpi, vs_name, drawn):
    """vs_model_1d; drawn: which depths."""
    z, start = np.loadtxt(step.path("start_model.csv"), delimiter=",", skiprows=1, unpack=True)
    q = np.loadtxt(step.path("vs_model.csv"), delimiter=",", skiprows=1)
    q = q[(q[:, 5] > 0) & (q[:, 2] < z[-1])]  # nodes with data, above the fixed half-space
    q = q[drawn(q[:, 2])]
    depth = np.unique(q[:, 2])
    _, place = np.unique(q[:, :2], axis=0, return_inverse=True)
    v = np.full((place.max() + 1, depth.size), np.nan)
    v[place.ravel(), np.searchsorted(depth, q[:, 2])] = q[:, 3]
    if depth.size < 2:
        step.say("  vs_model_1d.png not drawn: the model has one depth above its half-space")
        return
    median = np.nanmedian(v, axis=0)
    v = v[np.isfinite(v).all(axis=1)] if np.isfinite(v).all(axis=1).any() else v
    away = np.nanmean(np.abs(v / median - 1), axis=1)
    order = np.argsort(-away)  # the near ones on top
    order = order[np.unique(np.linspace(0, order.size - 1, min(order.size, PROFILES)).astype(int))]
    lines = [_layers(depth[ok], v[k, ok]) for k in order for ok in [np.isfinite(v[k])]]
    dashed, black = _layers(z[z <= depth[-1] + 1e-6], start[z <= depth[-1] + 1e-6]), _layers(depth, median)
    lo, hi = np.percentile(np.concatenate([v for v, _ in lines]), (0.3, 99.7))
    lo, hi = min(lo, dashed[0].min()), max(hi, dashed[0].max())
    pad = 0.05 * (hi - lo) or 0.01 * hi

    def make(cv, relief):
        fig = cv.fig
        ax = Panel((lo - pad, hi + pad), (0, depth[-1]), 7.5, 10.0, down=True)
        cpt = cv.cpt("away", colours.RESOLUTION[::-1], 0, np.percentile(away, 95))
        path = os.path.join(cv.tmp, "profiles.txt")
        with open(path, "w") as fh:
            for k, xy in zip(order, lines):
                fh.write("> -Z%.6g\n" % away[k])
                np.savetxt(fh, np.c_[xy], fmt="%.5g")
        fig.plot(data=path, pen="0.35p+z", cmap=cpt, **ax.at)
        fig.plot(data=np.c_[dashed], pen="1.6p,gray45,5_3", **ax.at)
        fig.plot(data=np.c_[black], pen="2p,black", **ax.at)
        ax.frame(fig, "%s (km/s)" % vs_name, "Depth (km)")
        legend(ax, fig, [line("1.6p,gray45,4_2", "Starting model"), line("2p,black", "Final model, median")], "BL")

    return G.draw({"plots": {"dpi": dpi}}, make, step.fig("vs_model_1d"), step.say)


def residuals(pdir, out, dpi):
    from ..inversion.run import kept_both

    first, last = (np.loadtxt(os.path.join(pdir, "residual%s.dat" % k), ndmin=2) for k in ("First", "Last"))
    both = kept_both(first, last)  # the same travel times for both models
    before, after = (r[both, 2] - r[both, 1] for r in (first, last))
    k, unit = (1.0, "s") if before.std() >= 1.0 else (1e3, "ms")
    before, after = k * before, k * after
    lim = np.percentile(np.abs(np.r_[before, after]), 99.0)
    bins = np.linspace(-lim, lim, 41)
    middle = 0.5 * (bins[1:] + bins[:-1])
    n0, n1 = (100 * np.histogram(r, bins)[0] / r.size for r in (before, after))
    text = ["mean %.3g %s, std %.3g %s" % (r.mean(), unit, r.std(), unit) for r in (before, after)]

    def make(cv, relief):
        fig = cv.fig
        ax = Panel((-lim, lim), (0, 1.3 * max(n0.max(), n1.max())), 9.5, 6.5)  # room for the legend
        fig.plot(x=middle, y=n0, style="b%gu" % (bins[1] - bins[0]), fill="gray70", pen="0.3p,white", **ax.at)
        edge = np.repeat(bins, 2)
        fig.plot(x=edge, y=np.r_[0, np.repeat(n1, 2), 0], pen="1.4p,%s" % colours.RED, **ax.at)
        ax.frame(fig, "Observed - predicted travel time (%s)" % unit, "Share of the travel times (%)")
        entries = [symbol("s", 0.28, "gray70", "0.3p,gray70", "Starting model: " + text[0]),
                   symbol("s", 0.28, "white", "1.2p,%s" % colours.RED, "Final model: " + text[1])]  # fmt: skip
        legend(ax, fig, entries, "TL")

    return G.draw({"plots": {"dpi": dpi}}, make, out)


def lcurve(cfg, step):
    a = np.loadtxt(step.path("lcurve.csv"), delimiter=",", skiprows=1, ndmin=2)
    weight, x, y = a[:, 0], 100 * a[:, 1], 100 * a[:, 2]
    in_use = float(cfg["inv"]["weight"])
    bend = corner(a[:, 4])

    def make(cv, relief):
        fig = cv.fig
        (x0, x1), (y0, y1) = ((v.min(), v.max()) for v in (x, y))
        dx, dy = x1 - x0, y1 - y0
        ax = Panel((x0 - 0.08 * dx, x1 + 0.14 * dx), (max(0, y0 - 0.1 * dy), y1 + 0.17 * dy), 9.0, 7.0)
        fig.plot(x=x, y=y, pen="0.8p,black,4_2", **ax.at)
        for k, (w, p, q) in enumerate(zip(weight, x, y)):
            colour = colours.RED if k == bend else "black"
            fig.plot(
                x=[p], y=[q], style="c0.2c", fill="white", pen="%gp,%s" % (1.6 if k == bend else 0.9, colour), **ax.at
            )
            fig.text(x=p, y=q, text="%g" % w, font="9p,%s,%s" % (G.FONT, colour), justify="LM",
                     angle=45, offset="0.14c/0.14c", no_clip=True, **ax.at)  # fmt: skip
        ax.frame(fig, "rms travel-time residual (%)", "rms model roughness (%)")
        ax.title(fig, "weight in use: %g (inv.weight)%s" % (in_use, "; red: corner" if bend is not None else ""))

    with step.figure("lcurve"):
        G.draw(cfg, make, step.fig("lcurve"), step.say)


def starts(cfg, step):
    t = np.genfromtxt(step.path("starts.csv"), delimiter=",", names=True, ndmin=1)
    change = 100 * (t["start_faster_kms"].sum() / t["start_own_kms"].sum() - 1)
    names = (("own", "of swant inv", "black"), ("faster", "%.3g %% faster" % change, "#c0392b"),
             ("slower", "%.3g %% slower" % change, "#2c6fbb"), ("linear", "linear", "gray60"))  # fmt: skip
    v = np.array([t[n] for n in t.dtype.names if n.endswith("_kms")])
    margin = 0.05 * np.ptp(v)
    w, h, gap = 6.0, 9.0, 0.6

    def make(cv, relief):
        fig = cv.fig
        for k, (when, title) in enumerate((("start", "Starting models"), ("final", "Final models"))):
            cv.at(k * (w + gap), 0)  # the same velocities in both: how far they come together
            ax = Panel((v.min() - margin, v.max() + margin), (0, t["depth_km"].max()), w, h, down=True)
            for name, _, colour in names[::-1]:
                x, y = _layers(t["depth_km"], t["%s_%s_kms" % (when, name)])
                fig.plot(x=x, y=y, pen="1.6p,%s" % colour, **ax.at)
            ax.frame(fig, "%s (km/s)" % VS[cfg["data"]["wave"]], "Depth (km)", left=k == 0)
            ax.title(fig, title)
            if k == 0:  # the colours of both
                legend(ax, fig, [line("1.6p,%s" % c, text) for _, text, c in names], "BL")

    with step.figure("starts"):
        G.draw(cfg, make, step.fig("starts"), step.say)
