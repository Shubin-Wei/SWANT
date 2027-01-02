"""The figures of the tutorials and of the features, from the PDF files that the steps wrote.

python docs/scripts/result_figures.py REGIONAL LOVE DENSE LINE QUICK [NAME...]

REGIONAL, LOVE, DENSE, LINE: the output folders of the tutorials; QUICK: that of the example on the page Installation.  NAME: only the figures whose file names contain it.
"""

import sys
from pathlib import Path

from web import svg

HERE = Path(__file__).resolve().parents[1] / "figures"
FIGURES = {  # figure of the website: tutorial, its PDF
    "regional/stations": ("regional", "1_clean/stations"),
    "manual/spectra": ("regional", "1_clean/spectra"),
    "regional/spectrogram": ("regional", "1_clean/spectrogram"),
    "regional/ccf_waveforms": ("regional", "2_cc/ccf_waveforms"),
    "regional/ccf_image": ("regional", "2_cc/ccf_image"),
    "regional/ccf_time": ("regional", "2_cc/ccf_time_TA.G12A_TA.K15A"),
    "regional/noise_direction": ("regional", "2_cc/noise_direction"),
    "regional/fj_reference": ("regional", "3_disp/fj_reference"),
    "regional/pair": ("regional", "3_disp/pair_TA.G13A_TA.I18A"),
    "regional/dispersion": ("regional", "3_disp/dispersion"),
    "regional/vs_model_1d": ("regional", "4_inv/vs_model_1d"),
    "regional/residuals": ("regional", "4_inv/residuals"),
    "regional/slices": ("regional", "4_inv/slices"),
    "regional/sections": ("regional", "4_inv/sections"),
    "regional/sections_change": ("regional", "4_inv/sections_change"),
    "regional/paths": ("regional", "4_inv/paths"),
    "regional/coverage": ("regional", "4_inv/coverage"),
    "regional/checker": ("regional", "5_checker_150km/checker"),
    "regional/resolution_length": ("regional", "5_resolution/resolution_length"),
    "regional/errors": ("regional", "5_resolution/errors"),
    "dense/stations": ("dense", "1_clean/stations"),
    "dense/ccf_image": ("dense", "2_cc/ccf_image"),
    "dense/noise_direction": ("dense", "2_cc/noise_direction"),
    "dense/fj_reference": ("dense", "3_disp/fj_reference"),
    "dense/dispersion": ("dense", "3_disp/dispersion"),
    "dense/vs_model_1d": ("dense", "4_inv/vs_model_1d"),
    "dense/slices": ("dense", "4_inv/slices"),
    "dense/checker": ("dense", "5_checker_3km/checker"),
    "dense/errors": ("dense", "5_resolution/errors"),
    "line/stations": ("line", "1_clean/stations"),
    "line/ccf_image": ("line", "2_cc/ccf_image"),
    "line/fj_reference_local": ("line", "3_disp/fj_reference_local"),
    "line/dispersion": ("line", "3_disp/dispersion"),
    "line/sections": ("line", "4_inv/sections"),
    "line/sections_change": ("line", "4_inv/sections_change"),
    "line/checker": ("line", "5_checker_2km/checker"),
    "line/errors_sections": ("line", "5_resolution/errors_sections"),
    "installation/quick": ("quick", "4_inv/slices"),
    "anisotropy/orientation": ("love", "5_orientation/orientation"),
    "anisotropy/ccf_image": ("love", "2_cc/ccf_image"),
    "anisotropy/fj_reference": ("love", "3_disp/fj_reference"),
    "anisotropy/dispersion": ("love", "3_disp/dispersion"),
    "anisotropy/slices": ("love", "4_inv/slices"),
    "anisotropy/radial": ("regional", "5_joint/anisotropy"),
    "anisotropy/radial_sections": ("regional", "5_joint/anisotropy_sections"),
    "anisotropy/azimuthal": ("regional", "5_azimuthal/depth"),
    "features/velocity_maps": ("dense", "5_maps/phase_velocity"),
    "features/smoothing_weight": ("dense", "5_lcurve/lcurve"),
    "features/starting_models": ("dense", "5_starts/starts"),
    "features/averaging_kernels": ("dense", "5_resolution/averaging_kernels"),
    "features/recovery": ("dense", "5_checker_only_lon104.945to105_lat34.975to35.045_1.5to4km/checker_2"),
    "features/twostep": ("dense", "5_twostep/slices"),
}


if __name__ == "__main__":
    folders = dict(zip(("regional", "love", "dense", "line", "quick"), map(Path, sys.argv[1:6]), strict=True))
    for name, (tutorial, pdf) in FIGURES.items():
        if not sys.argv[6:] or any(part in name for part in sys.argv[6:]):
            step, file = pdf.split("/")
            svg(folders[tutorial] / step / "figures" / (file + ".pdf"), HERE / (name + ".svg"))
