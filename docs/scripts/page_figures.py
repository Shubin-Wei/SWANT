"""The figures of the tutorial and of the page on noise sources: SWANT's own figures of two examples.

python docs/scripts/page_figures.py QUICK SOURCES      QUICK: the work folder of the quick example, after swant
                                                       checker --size 3, resolution --errors and starts;
                                                       SOURCES: that of the noise_sources example
"""

import sys
from pathlib import Path

from PIL import Image

DOCS = Path(__file__).parents[1]
WIDTH = 1500  # pixels, of the figures of the tutorial
TUTORIAL = {
    "stations": "1_clean/figures/stations.png",
    "ccf_sections": "2_cc/figures/ccf_sections.png",
    "beam_power": "2_cc/figures/noise_direction.png",
    "fj_reference": "3_disp/figures/fj_reference.png",
    "phase_curves": "3_disp/figures/phase_curves.png",
    "pair": "3_disp/figures/pair_SY.Q012_SY.Q021.png",
    "start_model": "4_inv/figures/start_model.png",
    "residuals": "4_inv/figures/residuals.png",
    "slices": "4_inv/figures/slices.png",
    "section": "4_inv/figures/section_A.png",
    "checker": "5_checker_3km/figures/checker.png",
    "resolution": "5_resolution/figures/resolution.png",
    "errors": "5_resolution/figures/errors.png",
    "starts": "5_starts/figures/starts.png",
}


def save(image, path):
    """256 colours, chosen to cover the colour maps, and dithered: a third of the size of the full picture."""
    image = image.convert("RGB")
    palette = image.quantize(256, method=Image.Quantize.MAXCOVERAGE)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)


def shrink(image, width):
    return (
        image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        if image.width > width
        else image
    )


quick, sources = (Path(p) / "output" for p in sys.argv[1:])
for name, figure in TUTORIAL.items():
    save(shrink(Image.open(quick / figure), WIDTH), DOCS / "figures" / "tutorial" / (name + ".png"))
save(shrink(Image.open(sources / "5_sources/figures/sources.png"), 640), DOCS / "figures" / "noise_sources.png")
