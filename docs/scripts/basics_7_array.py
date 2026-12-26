"""Figures of docs/basics/7_array_design.md: what the aperture, the spacing and the days of recording decide.

python docs/scripts/basics_7_array.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, GREY, INK, ORANGE, band, phase_velocity, save, title, uniform_noise
from basics_tomography import Tomography, checkerboard


def square(per_side, width, seed=4):
    """Stations on a square grid of this width (km), each moved by up to a quarter of the spacing."""
    spacing = width / per_side
    at = (np.arange(per_side) + 0.5) * spacing - width / 2
    x, y = np.meshgrid(at, at)
    moved = np.random.default_rng(seed).uniform(-spacing / 4, spacing / 4, (per_side**2, 2))
    return np.c_[x.ravel(), y.ravel()] + moved


def aperture_and_spacing():
    fig, axs = plt.subplots(1, 2, figsize=(8, 4.4), gridspec_kw=dict(wspace=0.3))
    wavelength = np.geomspace(0.1, 30, 300)
    looks = ((ORANGE, "-"), (BLUE, "--"), (INK, "-."))
    for width, (colour, ls) in zip((3, 6, 12), looks):
        xy = square(7, width)
        i, j = np.triu_indices(len(xy), 1)
        r = np.hypot(*(xy[i] - xy[j]).T)
        share = [100 * np.mean(r >= 2 * w) for w in wavelength]
        deepest = np.interp(-10, -np.array(share), wavelength / 3)
        print("width %g km: longest pair %.1f km, 10 %% of the pairs reach a wavelength of %.1f km, depth %.1f km" % (
              width, r.max(), 3 * deepest, deepest))  # fmt: skip
        axs[0].plot(wavelength / 3, share, color=colour, ls=ls, lw=2.4, label="%g km" % width)
    axs[0].set(xlim=(0, 3), ylim=(0, 102), xlabel="Depth, 1/3 wavelength (km)")
    axs[0].set_ylabel("Pairs of two wavelengths or longer (%)")
    axs[0].legend(title="width of the array")
    title(axs[0], "a", "aperture: how deep")
    sizes = np.geomspace(0.4, 6, 14)
    for per_side, (colour, ls) in zip((6, 9, 14), looks):
        t = Tomography(square(per_side, 12), 6.4, 81, weight=0.15)
        rng, found = np.random.default_rng(1), []
        for size in sizes:
            true = checkerboard(t.x, t.y, size, 0.08)
            got = t.invert(t.residuals(true) + 0.01 * rng.normal(size=t.distance.size))
            found.append(100 * np.sum((true * got)[t.seen]) / np.sum(true[t.seen] ** 2))
        spacing = 12 / per_side
        print("spacing %.1f km, %d stations: half recovered at %.1f km" % (
              spacing, per_side**2, np.interp(50, found, sizes)))  # fmt: skip
        axs[1].plot(sizes, found, color=colour, ls=ls, lw=2.4, label="%.1f km" % spacing)
    axs[1].set(xlim=(0, 6), ylim=(0, 105), xlabel="Size of the pattern (km)", ylabel="Amplitude recovered (%)")
    axs[1].legend(title="station spacing", loc="lower right")
    title(axs[1], "b", "spacing: how small")
    save(fig, "7_aperture_and_spacing.png")


def days():
    """Signal-to-noise ratio of a stack of random noise as it grows, at two frequencies and distances."""
    fs, window, distance = 10.0, 100.0, 6.0
    f = np.fft.rfftfreq(int(fs * window), 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    k = 2 * np.pi * f / c
    rng = np.random.default_rng(0)
    counts = np.unique(np.geomspace(4, 1500, 14).astype(int))
    lag = window * np.fft.fftfreq(int(fs * window))
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for (low, high), colour, marker in zip(((0.5, 1.0), (1.0, 2.0)), (BLUE, ORANGE), "os"):
        use = band(f, low, high)
        inside = use > 0
        ratios = []
        for _ in range(8):
            total, done, row = np.zeros(f.size, complex), 0, []
            angle = rng.uniform(0, 2 * np.pi, 180)
            wave = np.exp(1j * np.outer(k[inside], np.cos(angle)) * distance)
            for n in counts:
                m = n - done
                noise = rng.normal(size=(m, inside.sum(), 180)) + 1j * rng.normal(size=(m, inside.sum(), 180))
                a = noise.sum(axis=2)
                b = np.einsum("wfs,fs->wf", noise, wave)
                total[inside] += np.sum(np.conj(a) * b, axis=0)
                done = n
                x = np.fft.irfft(total / n * use)
                signal = np.abs(np.fft.irfft(uniform_noise(f, distance, c) * use)).max() * 360
                row.append(signal / np.sqrt(np.mean(x[(np.abs(lag) > 20) & (np.abs(lag) < 45)] ** 2)))
            ratios.append(row)
        ratio = np.median(ratios, axis=0)
        hours = counts * window / 3600
        slope = np.polyfit(np.log(hours), np.log(ratio), 1)[0]
        print("%g-%g Hz: ratio %.1f after %.1f h, grows as the time to the power %.2f" % (
              low, high, ratio[-1], hours[-1], slope))  # fmt: skip
        ax.loglog(hours, ratio, marker, color=colour, ms=7, label="%g to %g Hz" % (low, high))
        ax.plot(hours, ratio[-1] * np.sqrt(hours / hours[-1]), color=GREY, lw=1.6, zorder=0)
    ax.plot([], [], color=GREY, label="square root of the time")
    ax.set_xticks([0.1, 1, 10], ["0.1", "1", "10"])
    ax.set_yticks([1, 3, 10, 30], ["1", "3", "10", "30"])
    ax.tick_params(which="minor", labelleft=False, labelbottom=False)
    ax.set(xlabel="Length of the records (hours)", ylabel="Signal-to-noise ratio", ylim=(0.9, 40))
    ax.legend(loc="upper left")
    save(fig, "7_recording_time.png")


if __name__ == "__main__":
    aperture_and_spacing()
    days()
