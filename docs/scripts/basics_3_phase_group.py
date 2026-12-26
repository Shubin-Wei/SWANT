"""Figures of docs/basics/3_phase_and_group.md: a wave packet and its crests, and the velocities that one phase allows.

python docs/scripts/basics_3_phase_group.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, DEPTH, GREY, INK, ORANGE, VS, phase_velocity, save, uniform_noise
from scipy.signal import hilbert

from swant import api


def packet():
    """A narrow band around 1 Hz at growing distances: the packet moves with U, a crest in it with c."""
    f0, fs = 1.0, 50.0
    f = np.fft.rfftfreq(int(60 * fs), 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    c0, u0 = (float(v([*DEPTH], [*VS], [1 / f0])[0]) for v in (api.phase_velocity, api.group_velocity))
    t = np.arange(int(60 * fs)) / fs
    first = round((6 / u0 - 6 / c0) * f0) / f0  # the crest that is in the middle of the packet at 6 km
    distances = np.arange(2, 10.5, 1)
    middle, crest = distances / u0, first + distances / c0
    fig, ax = plt.subplots(figsize=(8, 5.6))
    for r, tm, tc in zip(distances, middle, crest):
        x = np.fft.irfft(np.exp(-60 * (f - f0) ** 2 - 2j * np.pi * f * r / c))
        envelope = np.abs(hilbert(x))
        scale = 0.62 / envelope.max()
        ax.plot(t, r - x * scale, color=INK, lw=1)
        ax.plot(t, r - envelope * scale, color=GREY, lw=1.2)
        ax.plot(tm, r - np.interp(tm, t, envelope) * scale, "o", color=BLUE, ms=9, zorder=4)
        ax.plot(tc, r - np.interp(tc, t, x) * scale, "D", color=ORANGE, ms=8, zorder=4)
    ax.plot([], [], "o", color=BLUE, ms=9, label="middle of the packet: group velocity U = %.2f km/s" % u0)
    ax.plot([], [], "D", color=ORANGE, ms=8, label="one crest: phase velocity c = %.2f km/s" % c0)
    ax.set(xlim=(0, 20), ylim=(11.9, 1.1), xlabel="Time (s)", ylabel="Distance (km)", yticks=range(2, 11, 2))
    ax.legend(loc="lower left")
    save(fig, "3_packet_and_crest.png")


def candidates():
    """One pair, one measured phase: the phase velocities of the neighbouring numbers of cycles, and the reference."""
    fs, r = 20.0, 8.0
    f = np.fft.rfftfreq(4001, 1 / fs)
    true = phase_velocity(np.maximum(f, 0.1))
    ccf = np.fft.fftshift(np.fft.irfft(uniform_noise(f, r, true), 4001))
    freqs = np.round(np.geomspace(0.3, 3, 40), 3)
    reference = 1.06 * phase_velocity(freqs)
    m = api.measure_dispersion(ccf, fs, r, freqs, reference)
    ok = m.reason == 0
    print("accepted %d of %d, largest error %.2f %%" % (ok.sum(), ok.size,
          100 * np.abs(m.c[ok] / phase_velocity(freqs[ok]) - 1).max()))  # fmt: skip
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(freqs, reference, "--", color=INK, lw=2, label="reference, known roughly")
    for n in (-3, -2, -1, 1, 2, 3):
        time = r / m.c[ok] + n / freqs[ok]
        good = time > 0
        ax.plot(freqs[ok][good], r / time[good], "o", ms=4.5, color=GREY,
                label="same phase, other numbers of cycles" if n == -3 else None)  # fmt: skip
    ax.plot(freqs[ok], m.c[ok], "o", ms=5.5, color=BLUE, label="same phase, number of cycles chosen")
    ax.set_xscale("log")
    ax.set_xticks([0.3, 0.5, 1, 2, 3], ["0.3", "0.5", "1", "2", "3"])
    ax.set_xticks([], minor=True)
    ax.set(xlim=(0.3, 3.05), ylim=(0.4, 3.6), xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)")
    ax.legend(loc="upper right")
    save(fig, "3_number_of_cycles.png")


if __name__ == "__main__":
    packet()
    candidates()
