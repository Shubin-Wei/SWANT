"""Figures of docs/basics/1_noise_to_waves.md: random noise at two stations, and what its correlation becomes.

python docs/scripts/basics_1_noise.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, GREY, INK, ORANGE, band, phase_velocity, save, title, uniform_noise

from swant.plotting.style import CHANGE

DISTANCE = 6.0  # km between the two stations
FS, WINDOW = 10.0, 60.0  # Hz, s
FREQS = np.fft.rfftfreq(int(FS * WINDOW), 1 / FS)
C = phase_velocity(np.maximum(FREQS, 0.1))
BAND = band(FREQS, 0.5, 1.5)


def noise_windows(n, rng):
    """Spectra at the two stations in n windows: 200 sources all round, 20 to 40 km away, each with its own noise."""
    angle, away = rng.uniform(0, 2 * np.pi, 200), rng.uniform(20, 40, 200)
    source = away * np.exp(1j * angle)
    paths = np.abs(source - np.array([-DISTANCE / 2, DISTANCE / 2])[:, None])  # [station, source]
    wave = np.exp(-2j * np.pi * FREQS[:, None, None] * paths / C[:, None, None]) / np.sqrt(paths)
    noise = rng.normal(size=(n, FREQS.size, 200)) + 1j * rng.normal(size=(n, FREQS.size, 200))
    return np.einsum("wfs,fas->awf", noise, wave) * BAND


def in_time(spectrum):
    x = np.fft.fftshift(np.fft.irfft(spectrum))
    return x / np.abs(x).max()


def from_noise():
    rng = np.random.default_rng(2)
    lag = (np.arange(FREQS.size * 2 - 2) - (FREQS.size - 1)) / FS
    a, b = np.concatenate([noise_windows(100, np.random.default_rng([1, i])) for i in range(6)], axis=1)
    fig, axs = plt.subplots(4, 1, figsize=(8, 7.8), gridspec_kw=dict(hspace=0.66, height_ratios=[1.35, 1, 1, 1]))
    one = rng.integers(len(a))
    t = np.arange(lag.size) / FS
    for x, offset, colour, name in ((a, 1.1, INK, "A"), (b, -1.1, BLUE, "B")):
        trace = np.fft.irfft(x[one])
        axs[0].plot(t, trace / np.abs(trace).max() + offset, color=colour, lw=1)
        axs[0].text(-0.8, offset, name, ha="right", va="center", color=colour, fontsize=14)
    axs[0].set(xlim=(0, WINDOW), yticks=[])
    axs[0].set_xlabel("Time (s)", loc="right", labelpad=0)
    title(axs[0], "a", "one minute of noise at stations A and B, %g km apart" % DISTANCE)
    expected = in_time(uniform_noise(FREQS, DISTANCE, C) * BAND)
    for ax, letter, n, name in zip(axs[1:], "bcd", (1, 60, 600), ("1 minute", "1 hour", "10 hours")):
        ax.plot(lag, expected, color=ORANGE, lw=3.5, alpha=0.55, label="expected for uniform noise")
        ax.plot(
            lag, in_time((np.conj(a[:n]) * b[:n]).mean(axis=0)), color=INK, lw=1.1, label="correlation of the noise"
        )
        ax.set(xlim=(-20, 20), ylim=(-1.15, 1.15), yticks=[])
        title(ax, letter, "correlation of %s" % name)
    axs[1].set_xticklabels([])
    axs[2].set_xticklabels([])
    axs[3].set_xlabel("Time lag (s)")
    axs[3].legend(loc="upper center", bbox_to_anchor=(0.5, -0.5), ncols=2)
    save(fig, "1_noise_to_wave.png")


def by_direction():
    """The part of each source direction in the correlation, and the sum of all directions."""
    angle = np.arange(0, 180.5, 0.5)
    lag = (np.arange(FREQS.size * 2 - 2) - (FREQS.size - 1)) / FS
    k = 2 * np.pi * FREQS / C
    parts = np.exp(-1j * k * DISTANCE * np.cos(np.radians(angle))[:, None]) * BAND
    traces = np.fft.fftshift(np.fft.irfft(parts), axes=1)
    fig, (ax, low) = plt.subplots(
        2, 1, figsize=(8, 6), sharex=True, gridspec_kw=dict(height_ratios=[3, 1], hspace=0.28)
    )
    ax.pcolormesh(lag, angle, traces / np.abs(traces).max(), cmap=CHANGE, vmin=-0.7, vmax=0.7, shading="gouraud",
                  rasterized=True)  # fmt: skip
    ax.set(yticks=range(0, 181, 45), ylim=(180, 0))
    ax.set_ylabel("Angle of the source\nfrom the line (degrees)", linespacing=1.1)
    for y, text in ((10, "in line, on the side of A"), (170, "in line, on the side of B")):
        ax.text(-14.6 if y < 90 else 14.6, y, text, ha="left" if y < 90 else "right", va="center", fontsize=13)
    title(ax, "a", "the correlation that each source direction gives alone")
    total = traces.mean(axis=0)
    low.plot(lag, total / np.abs(total).max(), color=INK, lw=1.4)
    low.axhline(0, color=GREY, lw=0.7, zorder=0)
    low.set(xlim=(-15, 15), yticks=[], xlabel="Time lag (s)")
    title(low, "b", "their sum")
    save(fig, "1_source_directions.png")


if __name__ == "__main__":
    from_noise()
    by_direction()
