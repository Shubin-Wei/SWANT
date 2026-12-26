"""The figures of the documents that SWANT draws itself: from the figures of the runs to SVG.

    python docs/scripts/program_figures.py RUNS [NAME ...]

RUNS holds the runs by the names in FIGURES: tutorial (the run of the tutorial) and those of the examples (examples/*/run.sh).
A figure that is neither there nor in docs/figures gets a grey sheet with its name.
"""

import subprocess
import sys
from pathlib import Path

FIGURES = {  # file in docs/figures: run, step folder, figure of SWANT (the first that fits)
    "tutorial/stations": ("tutorial/output", "1_clean", "stations"),
    "tutorial/spectrogram": ("tutorial/output", "1_clean", "spectrogram"),
    "tutorial/spectra": ("tutorial/output", "1_clean", "spectra"),
    "tutorial/ccf_waveforms": ("tutorial/output", "2_cc", "ccf_waveforms"),
    "tutorial/ccf_image": ("tutorial/output", "2_cc", "ccf_image"),
    "tutorial/noise_direction": ("tutorial/output", "2_cc", "noise_direction"),
    "tutorial/ccf_time": ("tutorial/output", "2_cc", "ccf_time_*"),
    "tutorial/fj_reference": ("tutorial/output", "3_disp", "fj_reference"),
    "tutorial/pair": ("tutorial/output", "3_disp", "pair_*"),
    "tutorial/dispersion": ("tutorial/output", "3_disp", "dispersion"),
    "tutorial/vs_model_1d": ("tutorial/output", "4_inv", "vs_model_1d"),
    "tutorial/residuals": ("tutorial/output", "4_inv", "residuals"),
    "tutorial/slices": ("tutorial/output", "4_inv", "slices"),
    "tutorial/sections": ("tutorial/output", "4_inv", "sections"),
    "tutorial/paths": ("tutorial/output", "4_inv", "paths"),
    "tutorial/coverage": ("tutorial/output", "4_inv", "coverage"),
    "tutorial/checker": ("tutorial/output", "5_checker_*", "checker"),
    "tutorial/resolution_length": ("tutorial/output", "5_resolution", "resolution_length"),
    "tutorial/resolution_length_sections": ("tutorial/output", "5_resolution", "resolution_length_sections"),
    "tutorial/errors": ("tutorial/output", "5_resolution", "errors"),
    "tutorial/errors_sections": ("tutorial/output", "5_resolution", "errors_sections"),
    "tutorial/averaging_kernels": ("tutorial/output", "5_resolution", "averaging_kernels"),
    "gallery/quick": ("quick/output", "4_inv", "slices"),
    "gallery/velocity_maps": ("quick/output", "5_maps", "phase_velocity"),
    "gallery/love": ("love/output", "4_inv", "slices"),
    "gallery/radial_anisotropy": ("joint/rayleigh", "5_joint", "anisotropy"),
    "gallery/line": ("line/part2/output", "4_inv", "sections"),
    "gallery/dense_array": ("areal/part2/output", "4_inv", "slices"),
    "gallery/azimuths": ("love/output", "5_orientation", "orientation"),
    "gallery/noise_sources": ("noise_sources/output", "5_sources", "sources"),
    "gallery/reference_curve": ("quick/output", "3_disp", "fj_reference"),
    "gallery/higher_mode": ("areal/part2/output", "3_disp", "fj_reference"),
    "gallery/smoothing_weight": ("quick/output", "5_lcurve", "lcurve"),
    "gallery/starting_models": ("quick/output", "5_starts", "starts"),
    "gallery/checkerboard": ("quick/output", "5_checker_3km", "checker"),
    "gallery/averaging_kernels": ("quick/output", "5_resolution", "averaging_kernels"),
}
SHEET = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500">
<rect x="1" y="1" width="798" height="498" fill="#f2f4f7" stroke="#c4cad3"/>
<text x="400" y="258" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-size="26" fill="#7a8494">%s</text>
</svg>
"""

runs = Path(sys.argv[1])
for name in sys.argv[2:] or FIGURES:
    run, step, figure = FIGURES[name]
    to = Path(__file__).parents[1] / "figures" / (name + ".svg")
    to.parent.mkdir(parents=True, exist_ok=True)
    found = sorted(runs.glob("%s/%s/figures/%s.pdf" % (run, step, figure)))
    if found:
        subprocess.run(["pdftocairo", "-svg", found[0], to], check=True)
        print("%s  from %s" % (name, found[0].relative_to(runs)))
    elif not to.exists():
        to.write_text(SHEET % name.split("/")[1])
        print("%s  missing: %s/%s/figures/%s.pdf" % (name, run, step, figure))
