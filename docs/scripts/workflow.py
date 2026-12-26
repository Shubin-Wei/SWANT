"""The workflow figure of the home page: six boxes with a picture of a real result and the command of each step.

    python docs/scripts/workflow.py PICTURES OUT

PICTURES holds download.png, clean.png, correlate.png, dispersion.png, inversion.png and checks.png, all of the same shape
(workflow_pictures.py makes them from a run).  OUT keeps the figure as PDF; docs/figures/workflow.svg gets it as SVG.
"""

import sys
from pathlib import Path

import compare as C
from pygmt.params import Position

from swant.plotting import gmt as G

STEPS = (
    ("download", "Download", "swant download"),
    ("clean", "Clean", "swant clean"),
    ("correlate", "Correlate", "swant cc"),
    ("dispersion", "Measure dispersion", "swant disp"),
    ("inversion", "Invert for Vs", "swant inv"),
    ("checks", "Check the model", "swant checker"),
)
BLUE = "#1b3a6b"
WIDTH, HEIGHT = 5.4, 5.3  # cm, of a box
PICTURE = 4.9, 3.45  # cm
GAP, BETWEEN = 1.0, 1.1  # cm, between the boxes of a row and between the rows

pictures, out = Path(sys.argv[1]), Path(sys.argv[2])
size = 3 * WIDTH + 2 * GAP, 2 * HEIGHT + BETWEEN
at = dict(region=[0, size[0], 0, size[1]], projection="X%gc/%gc" % size)
ARROW = dict(pen="1.8p,%s" % BLUE, **at)
HEAD = "v0.38c+e+a50+g%s+h0" % BLUE


def make(cv, relief):
    fig = cv.at(1, 1)
    fig.basemap(frame="+n", **at)
    for n, (name, title, command) in enumerate(STEPS):
        x, y = n % 3 * (WIDTH + GAP), (1 - n // 3) * (HEIGHT + BETWEEN)
        middle = x + WIDTH / 2
        fig.plot(
            x=[middle],
            y=[y + HEIGHT / 2],
            style="R%gc/%gc/0.18c" % (WIDTH, HEIGHT),
            fill="white",
            pen="1.2p," + BLUE,
            no_clip=True,
            **at,
        )
        fig.text(x=middle, y=y + HEIGHT - 0.45, text="%d  %s" % (n + 1, title), font="12p,%s,%s" % (G.BOLD, BLUE), **at)
        corner = Position((x + (WIDTH - PICTURE[0]) / 2, y + 0.92), cstype="mapcoords")
        fig.image(pictures / (name + ".png"), position=corner, width="%gc/%gc" % PICTURE, **at)
        fig.text(x=middle, y=y + 0.45, text=command, font="11p,Courier-Bold,black", **at)
        if n % 3 < 2:  # to the next box of the row
            fig.plot(
                data=[[x + WIDTH + 0.12, y + HEIGHT / 2, x + WIDTH + GAP - 0.1, y + HEIGHT / 2]],
                style=HEAD + "+s",
                fill=BLUE,
                **ARROW,
            )
    middle, half = HEIGHT + BETWEEN / 2, WIDTH / 2  # from the last box above to the first below
    fig.plot(x=[size[0] - half, size[0] - half, half], y=[HEIGHT + BETWEEN, middle, middle], **ARROW)
    fig.plot(data=[[half, middle, half, HEIGHT + 0.08]], style=HEAD + "+s", fill=BLUE, **ARROW)


G.draw(C.SETTINGS, make, str(out / "workflow"))
C.svg(str(out / "workflow"))
