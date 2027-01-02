"""Figure of swant orient (5_orientation/figures/orientation), from data/orientation.csv: on coloured relief, an arrow at
every station in the direction its north channel really points, relative to most of the others; red: turned by more than
TURNED; with its name (of the NAMED most turned): a station that needs a look; without an arrow: one without an answer.  The angles, their errors and what to
look at are in the table."""

import numpy as np

from . import colours, maps
from . import gmt as G

NAMED = 30
TURNED = 10.0  # degrees


def read(path):
    """The names, places [n, 2], turns (degrees, NaN without an answer) and whether they need a look, of the stations of
    orientation.csv."""
    station, lon, lat, turn, check = np.loadtxt(
        path, delimiter=",", skiprows=1, usecols=(0, 1, 2, 3, 8), dtype=str, ndmin=2
    ).T
    return station, np.c_[lon, lat].astype(float), turn.astype(float), check != ""


def make(cfg, step):
    station, at, turn, listed = read(step.path("orientation.csv"))
    known = np.isfinite(turn)
    m = maps.Frame({n: dict(lon=x, lat=y) for n, (x, y) in zip(station, at)}, box=(11.0, 11.0))
    length = float(np.clip(0.55 * np.sqrt(m.width * m.height / len(station)), 0.35, 0.95))  # cm

    def draw(cv, relief):
        fig = cv.fig
        m.ground(fig, relief, maps.terrain(cv, relief) if relief else None)
        with np.errstate(invalid="ignore"):
            red = (np.abs(turn) > TURNED) | listed
        for some, colour in ((known & ~red, "black"), (known & red, colours.RED)):
            if some.any():
                arrows = np.c_[at[some], turn[some], np.full(some.sum(), length)]
                style = "V%.2fc+e+a45+h0.3" % (0.27 * length)
                fig.plot(data=arrows, style=style, pen="%.1fp,%s" % (1.6 * length, colour), fill=colour,
                         no_clip=True, **m.at)  # fmt: skip
        m.finish(fig)
        for k in [k for k in np.argsort(-np.abs(turn)) if known[k] and listed[k]][:NAMED]:
            fig.text(x=at[k, 0], y=at[k, 1], text=station[k], font="8p,%s,%s" % (G.BOLD, colours.RED), justify="LT",
                     offset="0.1c/-0.1c", no_clip=True, **m.at)  # fmt: skip

    with step.figure("orientation"):
        G.draw(cfg, draw, step.fig("orientation"), step.say, region=m.region)
