"""Figures of docs/basics/6_resolution.md: checkerboards of two sizes, and what waves make of a small one.

python docs/scripts/basics_6_resolution.py
"""

import matplotlib.pyplot as plt
import numpy as np
from basics_common import INK, save, title
from basics_tomography import Tomography, checkerboard
from scipy.special import hankel1

from swant.plotting.style import CHANGE

HALF = 8.0  # km, the array covers -HALF to HALF
VELOCITY, FREQUENCY = 2.0, 1.0  # km/s, Hz: a wavelength of 2 km
NOISE = 0.01  # of the travel times


def array(per_side=8, seed=4):
    """Stations on a square grid, each moved by up to a quarter of the spacing."""
    spacing = 2 * HALF / per_side
    at = (np.arange(per_side) + 0.5) * spacing - HALF
    x, y = np.meshgrid(at, at)
    moved = np.random.default_rng(seed).uniform(-spacing / 4, spacing / 4, (per_side**2, 2))
    return np.c_[x.ravel(), y.ravel()] + moved


def draw(ax, t, slowness, limit, letter, name):
    """The velocity change (%), where paths cross."""
    percent = np.where(t.seen, 100 * (1 / (1 + slowness) - 1), np.nan)
    im = ax.pcolormesh(t.axis, t.axis, percent, cmap=CHANGE, vmin=-limit, vmax=limit, shading="gouraud",
                       rasterized=True)  # fmt: skip
    ax.plot(*t.stations.T, "^", ms=3.5, mfc="w", mec=INK, mew=0.5)
    ax.set(aspect="equal", xlim=(-HALF, HALF), ylim=(-HALF, HALF), xticks=[-5, 0, 5], yticks=[-5, 0, 5])
    title(ax, letter, name)
    return im


def two_sizes(t):
    rng = np.random.default_rng(1)
    fig, axs = plt.subplots(
        2, 2, figsize=(8, 7.1), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.08, hspace=0.16)
    )
    for column, size in enumerate((4, 1)):
        true = checkerboard(t.x, t.y, size, 0.08)
        found = t.invert(t.residuals(true) + NOISE * rng.normal(size=t.distance.size))
        share = np.sum((true * found)[t.seen]) / np.sum(true[t.seen] ** 2)
        print("pattern of %g km: %.0f %% of the amplitude recovered" % (size, 100 * share))
        draw(axs[0, column], t, true, 8, "ab"[column], "pattern of %g km" % size)
        im = draw(axs[1, column], t, found, 8, "cd"[column], "recovered: %.0f %%" % (100 * share))
        axs[1, column].set_xlabel("Distance (km)")
        axs[column, 0].set_ylabel("Distance (km)")
    fig.colorbar(im, ax=axs, shrink=0.6, pad=0.03).set_label("Velocity change (%)")
    save(fig, "6_two_sizes.png")


def wave_residuals(t, slowness, step=0.125, wavelength=VELOCITY / FREQUENCY):
    """Relative delays of the phase of a wave, which feels the ground beside the path too.

    First-order scattering in two dimensions: the change of ln u at the receiver is the integral of
    2 k^2 s (i/4) H(k r1) H(k r2) / H(k r) over the plane, H the outgoing Hankel function; its phase is the delay."""
    k = 2 * np.pi / wavelength
    axis = np.arange(-1.5 * HALF, 1.5 * HALF, step) + step / 2
    x, y = np.meshgrid(axis, axis)
    s = slowness(x, y).ravel()
    delay = np.empty(t.distance.size)
    waves = {}
    for i, (a, b) in enumerate(zip(t.start, t.end)):
        for p in (a, b):
            if tuple(p) not in waves:
                r = np.maximum(np.hypot(x - p[0], y - p[1]).ravel(), step / 3)
                waves[tuple(p)] = hankel1(0, k * r).astype(np.complex64)
        change = np.sum(s * waves[tuple(a)] * waves[tuple(b)]) / hankel1(0, k * t.distance[i])
        delay[i] = (0.5j * k**2 * change).imag * step**2 / (k * t.distance[i])
    return delay


def disc_check():
    """The delay of a disc halfway along the path, as a share of the delay along the ray."""
    for paths in (4, 6, 10):
        ends = np.array([[-paths, 0.0], [paths, 0.0]])  # km: 2 km are a wavelength
        t = Tomography(ends, 12, 5)
        row = []
        for size in (1, 2, 4):
            delay = wave_residuals(t, lambda x, y, size=size: 0.05 * (np.hypot(x, y) < size / 2))[0]
            row.append(100 * delay * t.distance[0] / (0.05 * size))
        print("path of %d wavelengths, disc of 0.5, 1, 2 wavelengths: %.0f, %.0f, %.0f %% of the ray" % (paths, *row))


def rays_and_waves(t, size=2.0):
    """The same checkerboard, one wavelength across, with travel times along rays and with those of waves."""
    rng = np.random.default_rng(1)
    noise = NOISE * rng.normal(size=t.distance.size)
    # flat outside the array, for the waves that pass there
    edge = lambda v: np.clip((HALF + 0.5 - np.abs(v)) / 0.5, 0, 1)
    pattern = lambda x, y: checkerboard(x, y, size, 0.08) * edge(x) * edge(y)
    true = pattern(t.x, t.y)
    fig, axs = plt.subplots(1, 3, figsize=(8, 3.3), sharey=True, gridspec_kw=dict(wspace=0.08))
    draw(axs[0], t, true, 8, "a", "true pattern")
    for ax, letter, name, data in (
        (axs[1], "b", "rays", t.residuals(true)),
        (axs[2], "c", "waves", wave_residuals(t, pattern)),
    ):
        found = t.invert(data + noise)
        share = 100 * np.sum((true * found)[t.seen]) / np.sum(true[t.seen] ** 2)
        print("%s: %.0f %%" % (name, share))
        im = draw(ax, t, found, 8, letter, "%s: %.0f %%" % (name, share))
    for ax in axs:
        ax.set_xlabel("Distance (km)")
    axs[0].set_ylabel("Distance (km)")
    fig.colorbar(im, ax=axs, shrink=0.8, pad=0.02, ticks=[-8, -4, 0, 4, 8]).set_label("Velocity change (%)")
    save(fig, "6_rays_and_waves.png")


if __name__ == "__main__":
    two_sizes(Tomography(array(), 8.5, 69, shortest=2, weight=0.3))
    disc_check()
    rays_and_waves(Tomography(array(), 8.5, 69, shortest=4, weight=0.3))
