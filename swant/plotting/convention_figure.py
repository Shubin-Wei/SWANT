"""phase_convention.png (swant cc with correlations.folder): the phase left in the correlations, read as
correlations.convention states, after the surface wave of a cross-correlation is taken off (swant.phase_convention).
One point per frequency, darker the more it weighs in the mean; from the average of the two lag branches, or from half
their difference where only that decides (the log says so).  Dashed lines: where the points of files lie that hold
something else than stated."""

import numpy as np
from matplotlib.colors import to_rgba

from ..config import CONVENTIONS
from ..phase_convention import shown
from . import style
from .style import plt

LABEL = {"C": "$C$", "minus_C": "$-C$", "dC/dt": "d$C$/d$t$", "minus_dC/dt": "$-$d$C$/d$t$"}


def make(cfg, step):
    freqs, phase, weight = np.loadtxt(step.path("phase_convention.csv"), delimiter=",", skiprows=1, ndmin=2).T
    stated, dpi = cfg["correlations"]["convention"], int(cfg["plots"]["dpi"])
    draw(step.fig("phase_convention"), freqs, phase, weight, stated, dpi)


def draw(out, freqs, phase, weight, stated, dpi):
    """phase (degrees), weight: phase_convention.common_phase at freqs."""
    style.apply()
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ok = np.isfinite(phase)
    y = (phase[ok] + 135) % 360 - 135  # -135 to 225 degrees: the four conventions away from the edges
    rgba = [to_rgba(style.BLUE, 0.1 + 0.9 * w) for w in weight[ok] / np.max(weight[ok], initial=0)]
    ax.scatter(style.abscissa(freqs[ok]), y, c=rgba, s=60, zorder=3)
    for relative, turn in CONVENTIONS.items():
        agree = relative == "C"
        ax.axhline(turn, color="k" if agree else "0.55", ls="-" if agree else "--", lw=1.1, zorder=1)
        text = LABEL[shown(stated, relative)] + (" (as stated)" if agree else "")
        ax.text(1.01, turn, text, transform=ax.get_yaxis_transform(), va="center")
    ax.set_ylim(-135, 225)
    ax.set_yticks([-90, 0, 90, 180])
    ax.set_ylabel("Remaining phase (degrees)")
    if style.by_period(freqs.max()):
        style.freq_axis(ax, freqs)
    else:
        ax.set_xscale("log")
        ax.set_xlim(freqs[0] / 1.1, freqs[-1] * 1.1)
        style.plain_log(ax.xaxis)
        ax.set_xlabel("Frequency (Hz)")
    style.save(fig, out, dpi)
