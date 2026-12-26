"""The figures of the tutorial, SWANT's own figures of the quick example, and the pictures of the gallery, cut out of
the figures of the examples.

    python docs/scripts/page_figures.py WORK      WORK: the work folder of the quick example, after swant checker
                                                  --size 3 and swant resolution
"""

import sys
from pathlib import Path

from PIL import Image

DOCS = Path(__file__).parents[1]
EXAMPLES = DOCS.parent / "examples"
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
}
SIZE = 480, 360  # pixels, of the pictures of the gallery
SLICE = 0.5335, 0.0315, 0.755, 0.3555  # the map at 0.4 km in slices.png
GALLERY = {  # name: (figure, left, top, right, bottom as shares of its width and height)
    "resolution": ("methods/resolution/figures/resolution.png", 0.34, 0.045, 0.66, 0.46),
    "smoothing": ("methods/smoothing/figures/smoothing.png", 0.02, 0.05, 0.335, 0.48),
    "noise_direction": ("methods/noise_direction/figures/noise_direction.png", 0, 0.155, 0.2805, 0.835),
    "noise_sources": ("methods/noise_sources/figures/noise_sources.png", 0.02, 0.085, 0.51, 0.93),
    "reference": ("../docs/figures/tutorial/fj_reference.png", 0.0, 0.0, 1.0, 1.0),
    "existing_correlations": ("methods/existing_correlations/figures/existing_correlations.png", 0.01, 0.1, 0.49, 1),
    "maps": ("methods/maps/figures/maps.png", 0.3644, 0.3527, 0.59, 0.617),
    "group_velocity": ("methods/group_velocity/figures/group_velocity.png", 0.7015, 0.4448, 0.8806, 0.648),
    "waves": ("methods/waves/figures/waves.png", 0.627, 0.0636, 0.8829, 0.4059),
    "love": ("methods/love/figures/love.png", 0.0901, 0.7183, 0.3255, 0.9344),
    "joint": ("methods/joint/figures/joint.png", 0.0901, 0.7183, 0.3255, 0.9344),
    "python": ("methods/python/figures/my_figure.png", 0.03, 0.532, 0.49, 0.995),
    "regional": ("workflows/regional/figures/comparison.png", 0.0954, 0.415, 0.4514, 0.6536),
    "areal": ("workflows/areal/figures/5_inversion.png", 0.324, 0.0335, 0.544, 0.2875),
    "line": ("workflows/line/figures/5_inversion.png", 0.0775, 0.36, 0.878, 0.6035),
}


def save(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)


def shrink(image, width):
    return (
        image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        if image.width > width
        else image
    )


output = Path(sys.argv[1]) / "output"
for name, figure in TUTORIAL.items():
    save(shrink(Image.open(output / figure), WIDTH), DOCS / "figures" / "tutorial" / (name + ".png"))
for name, (figure, *box) in {"quick": (output / TUTORIAL["slices"], *SLICE), **GALLERY}.items():
    image = Image.open(EXAMPLES / figure).convert("RGB")
    image = image.crop([round(share * size) for share, size in zip(box, 2 * image.size)])
    image.thumbnail(SIZE, Image.LANCZOS)
    page = Image.new("RGB", SIZE, "white")
    page.paste(image, ((SIZE[0] - image.width) // 2, (SIZE[1] - image.height) // 2))
    save(page, DOCS / "figures" / "gallery" / (name + ".png"))
