"""Figures of docs/basics/5_dispersion_to_vs.md: many models with one dispersion curve, and what smoothing chooses.

python docs/scripts/basics_5_inversion.py          about 2 minutes on 4 cores
"""

from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from basics_common import BLUE, DEPTH, GREY, INK, ORANGE, VS, save, title
from scipy.optimize import least_squares

from swant import api

FREQS = np.geomspace(0.4, 5, 14)
ERROR = 0.01  # of the measured velocities


def measured():
    true = api.phase_velocity(DEPTH, VS, 1 / FREQS)
    return true * (1 + ERROR * np.random.default_rng(3).normal(size=FREQS.size))


def one_model(seed):
    """A model from a random start, with 6 nodes at random depths, that fits the curve within its error; or None."""
    rng, data = np.random.default_rng(seed), measured()
    depth = np.r_[0, np.sort(np.exp(rng.uniform(np.log(0.05), np.log(4), 6)))]
    if np.diff(depth).min() < 0.03:
        return None

    def residuals(ln_vs):
        return np.nan_to_num(api.phase_velocity(depth, np.exp(ln_vs), 1 / FREQS) / data - 1, nan=1.0) / ERROR

    start = np.log(np.interp(depth, DEPTH, VS)) + rng.normal(size=depth.size) * 0.3
    start = np.clip(start, np.log(0.25), np.log(4))
    found = least_squares(residuals, start, diff_step=0.01, bounds=(np.log(0.2), np.log(4.5)), max_nfev=15)
    rms = np.sqrt(np.mean(found.fun**2))
    return (depth, np.exp(found.x)) if rms < 1.2 else None


def many_models(tries=240):
    with ProcessPoolExecutor(4) as pool:
        models = [m for m in pool.map(one_model, range(tries)) if m is not None]
    print(len(models), "models; 5-95 % range of Vs (km/s):")
    for z in (0, 0.1, 0.2, 0.5, 1, 1.5, 2, 3):
        print("  %.1f km: %.2f to %.2f" % (z, *np.percentile([np.interp(z, *m) for m in models], [5, 95])))
    fig, axs = plt.subplots(1, 2, figsize=(8, 4.8), gridspec_kw=dict(wspace=0.3))
    fine = np.geomspace(0.4, 5, 50)
    for m in models:
        axs[0].plot(fine, api.phase_velocity(*m, 1 / fine), color=GREY, lw=0.7, alpha=0.6)
        axs[1].plot(np.r_[m[1], m[1][-1]], np.r_[m[0], 9], color=GREY, lw=0.9, alpha=0.7)
    axs[0].errorbar(FREQS, measured(), 2 * ERROR * measured(), fmt="o", color=BLUE, ms=5, zorder=4, label="measured")
    axs[1].plot(VS, DEPTH, color=INK, lw=2.4, label="true ground")
    for ax in axs:
        ax.plot([], [], color=GREY, label="%d models" % len(models))
        ax.legend(loc="upper right")
    axs[0].set_xscale("log")
    axs[0].set_xticks([0.5, 1, 2, 5], ["0.5", "1", "2", "5"])
    axs[0].set_xticks([], minor=True)
    axs[0].set(xlabel="Frequency (Hz)", ylabel="Phase velocity (km/s)", xlim=(0.38, 5.3))
    axs[1].set(xlabel="Vs (km/s)", ylabel="Depth (km)", xlim=(0, 4.5), ylim=(3, 0))
    title(axs[0], "a", "they fit the curve equally well")
    title(axs[1], "b", "the models themselves")
    save(fig, "5_many_models.png")


def smooth_models():
    """Damped least squares for ln Vs with three weights of the smoothing (first differences over the nodes)."""
    data = measured()
    depth = np.r_[0, np.geomspace(0.05, 5, 22)]
    start = np.log(np.full(depth.size, 1.5))
    fig, axs = plt.subplots(1, 3, figsize=(8, 4.8), sharey=True, gridspec_kw=dict(wspace=0.08))
    choices = ((0.03, "too little smoothing"), (1.0, "in between"), (30.0, "too much smoothing"))
    for ax, letter, (weight, name) in zip(axs, "abc", choices):

        def residuals(x, weight=weight):
            fit = (api.phase_velocity(depth, np.exp(x), 1 / FREQS) / data - 1) / ERROR
            return np.r_[np.nan_to_num(fit, nan=100), weight * np.diff(x) * 10]

        x = least_squares(residuals, start, diff_step=0.01, bounds=(np.log(0.1), np.log(6)), max_nfev=40).x
        rms = 100 * ERROR * np.sqrt(np.mean(residuals(x)[: FREQS.size] ** 2))
        print("%s: rms misfit %.2f %%" % (name, rms))
        ax.plot(VS, DEPTH, color=INK, lw=2.4, label="true")
        ax.plot(np.exp(x), depth, color=ORANGE, lw=2, label="model")
        ax.set(xlim=(0, 4.5), ylim=(3, 0), xlabel="Vs (km/s)")
        title(ax, letter, "%s\nmisfit %.1f %%" % (name, rms))
    axs[0].set_ylabel("Depth (km)")
    axs[1].legend(loc="lower left", handlelength=1.2)
    save(fig, "5_smoothing.png")


if __name__ == "__main__":
    many_models()
    smooth_models()
