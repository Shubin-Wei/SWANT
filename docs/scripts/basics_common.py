"""What the figures of docs/basics share: the ground model, the colours, and the correlation in uniform noise."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.special import j0

from swant import api
from swant.plotting import style

FIGURES = Path(__file__).parents[1] / "basics" / "figures"

# The ground of all pages: soft sediment over rock, depth (km) and Vs (km/s), linear between the nodes.
DEPTH = np.array([0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5])
VS = np.array([0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2])

BLUE, ORANGE, GREEN, GREY = "#0072b2", "#d55e00", "#009e73", "0.6"  # told apart by colour-blind readers

style.apply()
plt.rcParams.update({"savefig.dpi": 200, "axes.titlesize": 14})


def phase_velocity(freqs):
    """Phase velocity (km/s) of the Rayleigh waves of the ground, from its values at 60 frequencies."""
    f = np.geomspace(0.1, 10, 60)
    return np.interp(freqs, f, api.phase_velocity(DEPTH, VS, 1 / f))


def band(freqs, low, high):
    """A band from low to high (Hz) with smooth edges half an octave wide."""
    x = np.log2(np.maximum(freqs, 1e-9))
    up = np.clip((x - np.log2(low)) * 2 + 1, 0, 1)
    down = np.clip((np.log2(high) - x) * 2 + 1, 0, 1)
    return np.sin(np.pi / 2 * np.minimum(up, down)) ** 2


def uniform_noise(freqs, distance, c):
    """Spectrum of the correlation of two stations in noise that comes equally from all sides (Aki 1957)."""
    return j0(2 * np.pi * freqs * distance / c)


def title(ax, letter, text):
    ax.set_title(r"$\bf{(%s)}$ %s" % (letter, text), loc="left")


def save(fig, name):
    fig.savefig(FIGURES / name, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
