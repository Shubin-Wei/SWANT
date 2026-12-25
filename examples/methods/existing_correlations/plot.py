"""The figure of the existing correlations example: one correlation in both forms, and the phase velocities read with the
right and with the wrong convention.

    python plot.py CONFIG_QUICK CONFIG_RIGHT CONFIG_WRONG OUT.png
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
from obspy.io.sac import SACTrace

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import panels  # noqa: E402
import truth  # noqa: E402

quick, right, wrong, figure = sys.argv[1:]
fig, axs = plt.subplots(
    1, 2, figsize=(8.2, 3.6), gridspec_kw=dict(left=0.08, right=0.98, top=0.9, bottom=0.15, wspace=0.26)
)
ax = axs[0]
work = os.path.dirname(os.path.abspath(right))
name = "SY.Q012_SY.Q021.sac"
for folder, text, color, style in (("sac_c", "C", "k", "-"), ("egf", "−dC/dt", "C3", "--")):
    sac = SACTrace.read(os.path.join(work, folder, name))
    f = np.fft.rfftfreq(len(sac.data), sac.delta)
    # 0.5-1.5 Hz
    band = np.fft.irfft(np.fft.rfft(sac.data) * np.exp(-(((f - 1.0) / 0.35) ** 2)), len(sac.data))
    lag = sac.b + sac.delta * np.arange(len(band))
    ax.plot(lag, band / np.abs(band).max(), color=color, ls=style, lw=1.2, label=text)
ax.set(xlim=(0, 10), xlabel="Lag (s)", ylabel="Amplitude, normalised", ylim=(-1.1, 1.4))
ax.legend(frameon=False, loc="upper left", ncol=2)
panels.title(ax, "a", "a pair %.1f km apart" % sac.dist)

ax = axs[1]
print("number of phase velocities, median error (%), median |error| (%)")
runs = (
    (quick, "from the records", "k", "-"),
    (right, "files, minus_dC/dt (right)", "C0", "--"),
    (wrong, "files, dC/dt (wrong)", "C3", "-"),
)
for path, text, color, style in runs:
    table, error, _ = truth.errors(api.load_config(path))
    f = np.unique(table["frequency_hz"])
    f = f[[np.sum(table["frequency_hz"] == v) >= 20 for v in f]]
    q = np.array([np.percentile(error[table["frequency_hz"] == v], [16, 50, 84]) for v in f]).T
    ax.fill_between(f, q[0], q[2], color=color, alpha=0.2, lw=0)
    ax.plot(f, q[1], color=color, ls=style, lw=1.6, label=text)
    print("  %-28s %5d  %6.2f  %5.2f" % (text, len(error), np.median(error), np.median(np.abs(error))))
ax.axhline(0, color="0.5", lw=0.7)
panels.log_ticks(ax, 0.45, 3)
ax.set(xlabel="Frequency (Hz)", ylabel="Error of c (%)", ylim=(-3, 34))
ax.legend(frameon=False)
panels.title(ax, "b", "phase velocities, median and 16–84 %")
fig.savefig(figure)
print("figure: %s" % figure)
