"""Figures of docs/basics/4_uneven_noise.md: noise that is stronger from one side, and a source inside the array.

python docs/scripts/basics_4_uneven_noise.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, DEPTH, GREY, INK, ORANGE, VS, band, phase_velocity, save, title, uniform_noise

from swant import api

ANGLES = np.radians(np.arange(0, 360, 1))


def energies(centre=90.0):
    """Noise energy by the direction it comes from, mean 1: varying smoothly 4.5 times, and 80 % of it in 45 degrees."""
    away = np.abs((np.degrees(ANGLES) - centre + 180) % 360 - 180)
    smooth = 1 + 3.5 * np.cos(np.radians(away) / 2) ** 4
    beam = 0.8 * (away <= 22.5) / np.sum(away <= 22.5) + 0.2 / ANGLES.size
    return smooth / smooth.mean(), beam / beam.mean()


def measured_velocity(noise, azimuth, wavelengths, frequency=1.0):
    """Phase velocity (km/s) that swant measures at one frequency on a path of this azimuth and length."""
    fs, n = 20.0, 3001
    f = np.fft.rfftfreq(n, 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    distance = wavelengths * phase_velocity(frequency) / frequency
    delay = np.cos(ANGLES - np.radians(azimuth))
    use = (f > 0.2) & (f < 4)
    spectrum = np.zeros(f.size, complex)
    spectrum[use] = np.exp(1j * np.outer(2 * np.pi * f[use] * distance / c[use], delay)) @ noise / noise.sum()
    freqs = frequency * np.geomspace(0.6, 1.6, 21)  # the middle one is the frequency
    m = api.measure_dispersion(np.fft.fftshift(np.fft.irfft(spectrum, n)), fs, distance, freqs, phase_velocity(freqs))
    return m.c[10] if m.reason[10] == 0 else np.nan


def one_side(wavelengths=4):
    azimuths = np.arange(0, 181, 5)
    even = measured_velocity(np.ones(ANGLES.size), 0, wavelengths)
    fig = plt.figure(figsize=(8, 5))
    right = fig.add_axes([0.42, 0.13, 0.58, 0.78])
    looks = (("a", BLUE, "s", "varies smoothly", 0.56), ("b", ORANGE, "o", "80 % from 45 degrees", 0.02))
    for noise, (letter, colour, marker, name, low) in zip(energies(), looks):
        ax = fig.add_axes([0.0, low, 0.3, 0.33], projection="polar")
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        ax.fill(ANGLES, noise, color=colour, alpha=0.35, lw=0)
        ax.plot(ANGLES, noise, color=colour, lw=2)
        ax.set_yticks([])
        ax.set_xticks(np.radians([0, 90, 180, 270]), ["N", "E", "S", "W"])
        ax.set_title("(%s)  %s" % (letter, name[0].upper() + name[1:]))
        error = np.array([100 * (measured_velocity(noise, a, wavelengths) / even - 1) for a in azimuths])
        print("%s: %.2f to %.2f %%, not measured on %d of %d" % (name, np.nanmin(error), np.nanmax(error),
              np.isnan(error).sum(), error.size))  # fmt: skip
        right.plot(azimuths, error, marker + "-", color=colour, ms=6, lw=1.8, label="noise of (%s)" % letter)
    right.axhline(0, color=GREY, lw=0.8, zorder=0)
    right.set(xlim=(-3, 183), xticks=[0, 45, 90, 135, 180], xlabel="Azimuth of the path (degrees)")
    right.set_ylabel("Error of the phase velocity (%)")
    right.legend(loc="upper center")
    title(right, "c", "paths of %d wavelengths" % wavelengths)
    save(fig, "4_noise_from_one_side.png")


def inside():
    """Correlations of all pairs in distant noise, without and with a source inside the array."""
    rng = np.random.default_rng(5)
    xy = rng.uniform(-4, 4, (13, 2))
    source, share = np.array([0.8, -0.5]), 0.15
    i, j = np.triu_indices(len(xy), 1)
    r = np.hypot(*(xy[j] - xy[i]).T)
    to_source = np.hypot(*(xy - source).T)
    fs, n = 20.0, 2001
    f = np.fft.rfftfreq(n, 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    window = band(f, 1.0, 2.0)
    k = 2 * np.pi * f / c
    even = uniform_noise(f, r[:, None], c)
    local = np.exp(-1j * k * (to_source[j] - to_source[i])[:, None])
    speed = api.group_velocity(DEPTH, VS, [1 / 1.4])[0]
    lag = (np.arange(n) - n // 2) / fs
    fig, axs = plt.subplots(1, 2, figsize=(8, 5.4), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.07))
    for ax, letter, spectrum, name in (
        (axs[0], "a", even, "distant noise only"),
        (axs[1], "b", (1 - share) * even + share * local, "with a source in the array"),
    ):
        x = np.fft.fftshift(np.fft.irfft(spectrum * window, n), axes=1)
        x = (x + x[:, ::-1]) / 2
        for d, trace in zip(r, x / np.abs(x).max(axis=1, keepdims=True)):
            ax.plot(lag, d - 0.3 * trace, color=INK, lw=0.8)
        ax.plot([0, 9 / speed], [0, 9], color=ORANGE, lw=2.6, ls="--", label="wave between the stations")
        ax.set(xlim=(0, 14), ylim=(9.2, 0), xlabel="Time lag (s)")
        title(ax, letter, name)
    axs[1].plot(np.abs(to_source[j] - to_source[i]) / speed, r, "o", color=BLUE, ms=6, label="wave of the source")
    axs[1].legend(*axs[1].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(-0.03, -0.14), ncols=2)
    axs[0].set_ylabel("Distance of the two stations (km)")
    save(fig, "4_source_inside.png")


if __name__ == "__main__":
    one_side()
    inside()
