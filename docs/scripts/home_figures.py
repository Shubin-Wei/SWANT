"""The six small pictures of the home page, cut from the figures of the tutorial on a regional network.

    python docs/scripts/home_figures.py REGIONAL

REGIONAL: the output folder of that tutorial.  docs/figures/home gets the pictures, 4:3 and equally large.
"""

import sys
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "figures" / "home"
SIZE = 640, 480  # pixels
CUTS = {  # picture: its figure, left and top edge and width of the cut, in parts of the width of the figure
    "data": ("1_clean/figures/stations", 0.190, 0.025, 0.760),
    "clean": ("1_clean/figures/spectrogram", 0.540, 0.5290, 0.255),
    "cc": ("2_cc/figures/ccf_image", 0.125, 0.395, 0.700),
    "disp": ("3_disp/figures/pair_TA.G13A_TA.I18A", 0.572, 0.3330, 0.320),
    "inv": ("4_inv/figures/slices", 0.380, 0.4160, 0.281),
    "checker": ("5_checker_150km/figures/checker", 0.285, 0.0290, 0.219),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, (figure, left, top, width) in CUTS.items():
        with Image.open(Path(sys.argv[1], figure + ".png")) as im:
            x, y, w = (round(v * im.width) for v in (left, top, width))
            cut = im.convert("RGB").crop((x, y, x + w, y + round(w * SIZE[1] / SIZE[0])))
        cut.resize(SIZE, Image.Resampling.LANCZOS).quantize(128).save(OUT / (name + ".png"), optimize=True)
