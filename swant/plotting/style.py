"""Shared matplotlib style of the figures that are not maps (journal style: serif STIX type, ticks inside)."""

import os

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

RED, BLUE, GREY = "#d62728", "#1f77b4", "0.55"
FAST, SLOW = "#e8201a", "#00a0d8"  # lines of the fastest and slowest velocity on correlations
ENERGY = LinearSegmentedColormap.from_list(
    "energy", ["#ffffff", "#cfe6fa", "#8cc8f0", "#ffe94a", "#ff9a1f", "#e8201a", "#8c0a0a"]
)
# GMT "seis" (red = slow, blue = fast), continuous
_SEIS = [
    (193.91, 0, 0),
    (241.72, 0, 0),
    (255, 34.531, 0),
    (255, 82.344, 0),
    (255, 130.16, 0),
    (255, 177.97, 0),
    (255, 225.78, 0),
    (255, 255, 0),
    (255, 255, 0),
    (198.28, 255, 10.312),
    (105.47, 255, 27.187),
    (47.813, 247.97, 67.5),
    (0, 235, 114.53),
    (0, 145, 196.09),
    (0, 67.5, 247.19),
    (0, 22.5, 219.06),
]
SEIS = LinearSegmentedColormap.from_list("seis", [tuple(v / 255 for v in c) for c in _SEIS])
SHARE = LinearSegmentedColormap.from_list(  # contributions: orange negative, white 0, blue positive
    "share", ["#a63603", "#fd8d3c", "#ffffff", "#6baed6", "#08306b"]
)
WAVES = "bwr"  # correlation amplitudes, -1 to 1
PERIOD_HZ = 1.0  # figures whose highest frequency is at most this use the period as their main axis
PERTURBATION = LinearSegmentedColormap.from_list("vs_anomaly", ["#c50000", "#ffffff", "#0032cc"], N=257)


def apply(scale=1.0):
    """Journal style: serif (STIX) type, ticks inside on all four sides, no frame around legends."""
    plt.rcParams.update(
        {
            "font.family": "STIXGeneral",
            "mathtext.fontset": "stix",
            "font.size": 13 * scale,
            "axes.labelsize": 15 * scale,
            "xtick.labelsize": 13 * scale,
            "ytick.labelsize": 13 * scale,
            "legend.fontsize": 12 * scale,
            "legend.frameon": False,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": True,
            "ytick.right": True,
            "xtick.major.size": 5,
            "ytick.major.size": 5,
            "xtick.minor.size": 2.5,
            "ytick.minor.size": 2.5,
            "xtick.major.pad": 6,
            "axes.linewidth": 0.9,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.05,
        }
    )


def by_period(f_max):
    """Whether a figure up to f_max (Hz) is drawn against period: long-period (regional) surface waves are described
    by their period, those of local arrays by their frequency."""
    return f_max <= PERIOD_HZ


def abscissa(f):
    """The frequencies f (Hz) as the x values of freq_axis: periods (s) when by_period."""
    f = np.asarray(f, float)
    return 1 / f if by_period(f.max()) else f


def band_text(lo, hi, period):
    """A band lo-hi (Hz) for titles: "5\u201310 s" (period) or "1\u20132 Hz (0.5\u20131 s)"."""
    t = "%g\u2013%g s" % (float("%.2g" % (1 / hi)), float("%.2g" % (1 / lo)))
    return t if period else "%g\u2013%g Hz (%s)" % (float("%.3g" % lo), float("%.3g" % hi), t)


def reciprocal_axis(ax, label):
    """The reciprocal of a logarithmic period or frequency axis on the top axis."""
    inverse = lambda x: 1 / np.clip(x, 1e-6, None)  # noqa: E731
    sec = ax.secondary_xaxis("top", functions=(inverse, inverse))
    lo, hi = sorted(1 / np.array(ax.get_xlim()))
    ticks = nice_log_ticks(lo, hi)
    sec.set_xticks(ticks)
    sec.set_xticklabels(["%g" % v for v in ticks])
    sec.minorticks_off()
    sec.tick_params(direction="in", pad=3)
    sec.set_xlabel(label, labelpad=5)
    ax.tick_params(axis="x", which="both", top=False)
    return sec


def nice_log_ticks(lo, hi):
    """1, 2, 5 x 10^n within [lo, hi]; 1-9 x 10^n when that leaves fewer than three."""
    for subs in ((1, 2, 5), range(1, 10)):
        t = [m * 10.0**e for e in range(int(np.floor(np.log10(lo))) - 1, int(np.ceil(np.log10(hi))) + 1) for m in subs]
        t = [v for v in t if lo * 0.999 <= v <= hi * 1.001]
        if len(t) >= 3:
            return t
    return t


def freq_axis(ax, f, top=True):
    """Logarithmic axis over the frequencies f, of the values abscissa(f): frequency with the period on the top axis,
    or period (by_period) with the frequency on the top axis; labelled 0.5, 1, 2, 5 ..."""
    names = ("Period (s)", "Frequency (Hz)") if by_period(np.max(f)) else ("Frequency (Hz)", "Period (s)")
    x = abscissa(f)
    log_axis(ax.xaxis)
    ax.set_xlim(x.min() / 1.02, x.max() * 1.02)
    ax.set_xlabel(names[0])
    if top:
        reciprocal_axis(ax, names[1])


def log_axis(axis):
    """Logarithmic axis labelled with plain numbers (0.5, 1, 2, 5 ...) instead of powers of ten."""
    from matplotlib.ticker import FuncFormatter, NullFormatter

    axis.axes.set_xscale("log") if axis is axis.axes.xaxis else axis.axes.set_yscale("log")
    axis.set_major_locator(_PlainLogLocator())
    axis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    axis.set_minor_formatter(NullFormatter())


def plain_log(axis):
    """Plain numbers on an axis that is already logarithmic."""
    from matplotlib.ticker import FuncFormatter, NullFormatter

    axis.set_major_locator(_PlainLogLocator())
    axis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    axis.set_minor_formatter(NullFormatter())


def _PlainLogLocator():
    """Ticks at 1, 2, 5 x 10^n; over less than a decade (where that leaves one or two ticks) at 1-9 x 10^n."""
    from matplotlib.ticker import LogLocator

    class Locator(LogLocator):
        def tick_values(self, vmin, vmax):
            lo, hi = sorted((vmin, vmax))
            self._subs = np.array([1.0, 2.0, 5.0]) if hi / max(lo, 1e-30) > 4 else np.arange(1.0, 10.0)
            return super().tick_values(vmin, vmax)

    return Locator(subs=(1.0, 2.0, 5.0))


def save(fig, out, dpi=300):
    """out without extension -> out.png."""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(out + ".png", dpi=dpi)
    plt.close(fig)
    return out + ".png"
