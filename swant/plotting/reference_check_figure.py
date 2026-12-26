"""Figure of the reference check of swant disp (3_disp/figures/reference_check.png), from data/reference_check.csv:
the reference curve, the phase velocity integrated from the measured group velocities with its limit (grey), and the
median of the measured phase velocities; below, the difference of the reference from the integrated curve."""

import numpy as np

from . import style
from .style import plt


def make(cfg, step):
    with open(step.path("reference_check.csv")) as fh:
        rows = fh.readlines()[1:]
    if rows:  # none: too few group velocities for the check, as the log says (reference_check.report)
        draw(np.loadtxt(rows, delimiter=",", ndmin=2), step.fig("reference_check"), int(cfg["plots"]["dpi"]))


def draw(table, out, dpi):
    f, c_ref, c_group, c_med, diff, limit = table.T
    style.apply()
    x = style.abscissa(f)
    fig, (ax, bx) = plt.subplots(
        2, 1, figsize=(8.0, 7.0), sharex=True, gridspec_kw=dict(height_ratios=[2.4, 1], hspace=0.06)
    )
    ax.fill_between(x, c_group * (1 - limit / 100), c_group * (1 + limit / 100), color="0.85", lw=0, label="Limit")
    ax.plot(x, c_group, "k-", lw=2.2, label="From the group velocities")
    ax.plot(x, c_med, "D", ms=5, mfc="#6a3d9a", mec="white", mew=0.5, label="Median of the accepted pairs")
    ax.plot(x, c_ref, "-", color=style.RED, lw=1.8, label="Reference")
    style.freq_axis(ax, f)
    ax.set_xlabel("")
    ax.set_ylabel("Phase velocity (km/s)")
    ax.legend(loc="upper left" if style.by_period(f[-1]) else "upper right")
    bx.fill_between(x, -limit, limit, color="0.85", lw=0)
    bx.axhline(0, color="k", lw=1.0)
    bx.plot(x, diff, "o-", color=style.RED, ms=4, lw=1.5)
    bx.set_ylabel("Difference (%)")
    style.freq_axis(bx, f, top=False)
    style.save(fig, out, dpi)
