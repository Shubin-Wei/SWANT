"""How to read an F-J spectrum (the figure of docs/tutorial/3_dispersion.md): guide points and a band limit, on the line example.

    python fj_guide.py LINE OUT          LINE: the work folder of examples/workflows/line

(a) part 1 with disp.fj_points [[0.45, 2.6], [2.0, 1.4]]; (b) part 2 with disp.fj_band_hz [0.3, 2].  One reference for
the whole line (disp.fj_window_wavelengths null), made by the same function as in swant disp.
"""

import os
import sys

import h5py
import matplotlib.pyplot as plt
import numpy as np

from swant import api, reference
from swant.plotting.style import ENERGY, RED

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "examples", "scripts"))
import panels  # noqa: E402

HIGHEST = 2.0  # Hz, the band limit of (b)


def reference_of(config, **disp):
    cfg = api.load_config(config)
    cfg["disp"].update(fj_window_wavelengths=None, **disp)
    with h5py.File(os.path.join(cfg["output_dir"], "3_disp", "data", "fj.h5"), "r") as h:
        return reference.build(cfg, None, None, h["freqs"][:], fj_image=h["image"][:])


def main():
    line, out = sys.argv[1:]
    guided = reference_of(os.path.join(line, "part1", "config.yaml"), fj_points=[[0.45, 2.6], [2.0, 1.4]])
    limited = reference_of(os.path.join(line, "part2", "config.yaml"), fj_band_hz=[0.3, HIGHEST])
    fig, axs = plt.subplots(1, 2, figsize=(9, 4.3), sharey=True, gridspec_kw=dict(wspace=0.06, left=0.06, right=0.9,
                                                                                bottom=0.12, top=0.92))  # fmt: skip
    # the label of a ridge: its place (Hz, km/s) and the point of the ridge it is about
    ridges = (("higher mode", (1.6, 3.7), (1.1, 2.8)), ("fundamental mode", (0.62, 1.25), (1.0, 1.93))), (
        ("higher mode", (1.3, 4.4), (0.93, 3.4)), ("fundamental mode", (0.62, 1.25), (0.9, 1.9)))  # fmt: skip
    for ax, ref, labels in zip(axs, (guided, limited), ridges):
        f, image = ref["freqs"], ref["fj_image"]
        im = ax.pcolormesh(f, ref["fj_c"], (image / image.max(axis=1, keepdims=True)).T, cmap=ENERGY, vmin=0, vmax=1,
                           shading="gouraud", rasterized=True)  # fmt: skip
        ax.plot(f, ref["fj_picks"], "o", ms=4, mfc="none", mec="k", label="peak followed")
        ax.plot(f, ref["c"], "k", lw=1.8, label="reference")
        for text, at, point in labels:
            ax.annotate(text, point, at, ha="center", va="center", fontsize=11, arrowprops=dict(arrowstyle="->"),
                        bbox=dict(fc="w", ec="none", pad=2, alpha=0.85))  # fmt: skip
        panels.log_ticks(ax, f[0], f[-1])
        ax.set(xlim=(f[0], f[-1]), ylim=(0.6, 5), xlabel="Frequency (Hz)")
    ax = axs[0]
    guides = guided["fj_guides"]
    ax.plot([g["guide_f"] for g in guides], [g["guide_c"] for g in guides], "+", color=RED, ms=12, mew=2,
            label="guide point (disp.fj_points)", zorder=5)  # fmt: skip
    ax.plot([g["row_f"] for g in guides], [g["peak_c"] for g in guides], "o", color=RED, ms=5.5, mec="k",
            label="nearest peak", zorder=6)  # fmt: skip
    ax.set_ylabel("Phase velocity (km/s)")
    ax.legend(loc="upper right", framealpha=0.9, edgecolor="none")
    panels.title(ax, "a", "guide points")
    ax = axs[1]
    ax.axvline(HIGHEST, color="k", ls="--", lw=1)
    ax.text(HIGHEST * 1.05, 3.1, "ridge lost\nabove %g Hz" % HIGHEST, fontsize=11,
            bbox=dict(fc="w", ec="none", pad=2, alpha=0.85))  # fmt: skip
    panels.title(ax, "b", "band limit (disp.fj_band_hz)")
    bar = fig.colorbar(im, cax=fig.add_axes([0.915, 0.12, 0.016, 0.8]), ticks=[0, 0.5, 1])
    bar.set_label("Amplitude, 1: largest at the frequency")
    fig.savefig(out, dpi=220)
    for name, ref in (("a", guided), ("b", limited)):
        print(name, ref["source"], np.round(np.c_[ref["freqs"], ref["fj_picks"]][::6], 2).tolist())


if __name__ == "__main__":
    main()
