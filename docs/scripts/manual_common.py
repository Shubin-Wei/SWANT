"""What the figures of docs/manual share: the ground model, the correlation in uniform noise, and drawing with GMT."""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pygmt
from scipy.special import j0

from swant import api
from swant.plotting import gmt

FIGURES = Path(__file__).parents[1] / "figures" / "manual"

# The ground of all figures: soft sediment over rock, depth (km) and Vs (km/s), linear between the nodes.
DEPTH = np.array([0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5])
VS = np.array([0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2])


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


def square_array(per_side, width, seed=4):
    """Stations on a square grid of this width (km), each moved by up to a quarter of the spacing."""
    spacing = width / per_side
    at = (np.arange(per_side) + 0.5) * spacing - width / 2
    x, y = np.meshgrid(at, at)
    moved = np.random.default_rng(seed).uniform(-spacing / 4, spacing / 4, (per_side**2, 2))
    return np.c_[x.ravel(), y.ravel()] + moved


def title(fig, letter, text):
    """(a) and a few words above the upper left corner of the panel."""
    fig.text(
        position="TL",
        justify="BL",
        offset="0c/0.18c",
        no_clip=True,
        text="(%s) %s" % (letter, text),
        font="9p,%s" % gmt.BOLD,
    )


def image(fig, x, y, z, cpt):
    """Values z [y, x] at evenly spaced x and y as a smooth image."""
    import xarray

    fig.grdimage(xarray.DataArray(z, coords={"y": y, "x": x}, dims=("y", "x")), cmap=cpt, interpolation="b")


def save(name, make):
    """make(canvas) draws the figure -> docs/figures/manual/name.svg."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, pygmt.config(**gmt.THEME):
        canvas = gmt.Canvas(tmp)
        canvas.fig.shift_origin(xshift="3c", yshift="3c")  # room for the labels left of and below the first panel
        make(canvas)
        canvas.fig.savefig(tmp + "/figure.pdf", crop="+m0.1c")
        subprocess.run(["pdftocairo", "-svg", tmp + "/figure.pdf", str(FIGURES / (name + ".svg"))], check=True)
