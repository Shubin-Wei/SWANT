"""Figures of docs/basics/2_surface_waves.md: the depths a frequency samples, and the dispersion curves.

python docs/scripts/basics_2_surface_waves.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, DEPTH, GREY, INK, ORANGE, VS, save, title

from swant import api

COLOURS = {3.0: INK, 1.0: BLUE, 0.5: ORANGE}  # Hz


def sensitivity(freqs, depth, wave="rayleigh", step=0.01):
    """Phase velocities, and their relative change for a relative change of Vs in 1 km of depth, [frequency, depth]."""
    vs = np.interp(depth, DEPTH, VS)
    c = api.phase_velocity(depth, vs, 1 / freqs, wave)
    kernel = np.empty((len(freqs), len(depth)))
    width = np.gradient(depth)
    for i in range(len(depth)):
        change = np.eye(len(depth))[i] * step * vs
        up, down = (api.phase_velocity(depth, vs + s * change, 1 / freqs, wave) for s in (1, -1))
        kernel[:, i] = (up - down) / c / (2 * step * width[i])
    return c, kernel, width


def depths():
    depth = np.r_[np.arange(0, 0.5, 0.04), np.geomspace(0.5, 9, 34)]
    fig, axs = plt.subplots(1, 2, figsize=(8, 4.8), sharey=True, gridspec_kw=dict(width_ratios=[1, 1.9], wspace=0.08))
    axs[0].plot(np.interp(depth, DEPTH, VS), depth, color=INK, lw=2)
    axs[0].set(xlabel="Vs (km/s)", ylabel="Depth (km)", ylim=(4, 0), xlim=(0, 3.6))
    title(axs[0], "a", "the ground")
    freqs = np.array(sorted(COLOURS))
    for wave in ("rayleigh", "love"):
        c, kernel, width = sensitivity(freqs, depth, wave)
        for f, cf, k in zip(freqs, c, kernel):
            share = np.cumsum(np.abs(k) * width) / np.sum(np.abs(k) * width)
            print("%s %.1f Hz: c %.2f km/s, wavelength %.2f km, half of the sensitivity above %.2f wavelengths, 90 %% "
                  "above %.2f" % (wave, f, cf, cf / f, *np.interp([0.5, 0.9], share, depth) * f / cf))  # fmt: skip
            if wave == "rayleigh":
                axs[1].plot(k / k.max(), depth, color=COLOURS[f], lw=2.2,
                            label="%g Hz: wavelength %.1f km" % (f, cf / f))  # fmt: skip
                axs[1].plot(1.06, cf / f / 3, marker="<", color=COLOURS[f], ms=9, clip_on=False)
    axs[1].axvline(0, color=GREY, lw=0.7, zorder=0)
    axs[1].set(xlim=(-0.12, 1.12))
    axs[1].set_xlabel("Sensitivity of the Rayleigh wave to Vs\n(largest value of each curve = 1)", linespacing=1.1)
    axs[1].legend(loc="lower right", bbox_to_anchor=(0.98, 0.04))
    title(axs[1], "b", "the depths each frequency samples")
    save(fig, "2_depth_sensitivity.png")


def dispersion():
    f = np.geomspace(0.2, 5, 60)
    fig, axs = plt.subplots(1, 2, figsize=(8, 3.9), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, letter, wave, colour in zip(axs, "ab", ("rayleigh", "love"), (BLUE, ORANGE)):
        ax.plot(f, api.phase_velocity(DEPTH, VS, 1 / f, wave), color=colour, lw=2.4, label="phase velocity c")
        ax.plot(f, api.group_velocity(DEPTH, VS, 1 / f, wave), color=colour, lw=2.4, ls="--", label="group velocity U")
        ax.set_xscale("log")
        ax.set_xticks([0.2, 0.5, 1, 2, 5], ["0.2", "0.5", "1", "2", "5"])
        ax.set(xlabel="Frequency (Hz)", xlim=(0.2, 5), ylim=(0.4, 2.8))
        ax.set_xticks([], minor=True)
        ax.legend(loc="upper right")
        title(ax, letter, "%s waves" % wave.capitalize())
    axs[0].set_ylabel("Velocity (km/s)")
    save(fig, "2_dispersion.png")


if __name__ == "__main__":
    depths()
    dispersion()
