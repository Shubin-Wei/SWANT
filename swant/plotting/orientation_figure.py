"""Figure of swant orient (5_orientation/figures/orientation), from data/orientation.csv: a point for every station on a
circle, in the direction its north channel really points relative to the azimuth it was given (after Scholz et al. 2016);
red, with its name (of the NAMED most turned): a station that needs a look.  The angles, their errors and what to look at
are in the table."""

import numpy as np
from scipy.optimize import isotonic_regression

from . import colours
from . import gmt as G

SIZE = 9.0  # cm, diameter of the outer circle
RING = 0.56  # radius of the circle of the points, of the outer one
APART = 3.5  # degrees between the names
NAMED = 30


def apart(turns):
    """The turns (degrees) moved as little as possible until they are APART from each other, for the names."""
    if not len(turns):
        return turns
    order = np.argsort(turns)
    gap = np.diff(turns[order], append=turns[order[0]] + 360)
    order = np.roll(order, -1 - int(np.argmax(gap)))  # the circle is opened at its widest gap
    start = turns[order[0]]
    shift = APART * np.arange(len(turns))
    out = np.empty(len(turns))
    out[order] = isotonic_regression((turns[order] - start) % 360 - shift).x + shift + start
    return out


def read(path):
    """The names, the turns (degrees) and whether they need a look, of the stations of orientation.csv with an answer."""
    station, turn, check = np.loadtxt(path, delimiter=",", skiprows=1, usecols=(0, 3, 8), dtype=str, ndmin=2).T
    known = np.isfinite(turn.astype(float))
    return station[known], turn[known].astype(float), check[known] != ""


def make(cfg, step):
    station, turn, listed = read(step.path("orientation.csv"))
    at = dict(region=[0, 360, 0, 1], projection="P%.2fc+a" % SIZE)

    def draw(cv, relief):
        fig = cv.fig
        for radius, pen in ((RING, "0.4p,gray60,1_2"), (1.0, "0.9p,black")):
            fig.plot(x=np.arange(361), y=np.full(361, radius), pen=pen, no_clip=True, **at)
        for azimuth in range(0, 360, 45):
            fig.plot(x=[azimuth] * 2, y=[0.975, 1.0], pen="0.7p", no_clip=True, **at)
            fig.text(x=azimuth, y=1.09, text="N" if azimuth == 0 else "%d@." % azimuth, no_clip=True,
                     font="11p,%s" % G.BOLD if azimuth == 0 else "9p,%s" % G.FONT, **at)  # fmt: skip
        for x, y in (([0, 180], [RING, RING]), ([90, 270], [RING, RING])):
            fig.plot(x=x, y=y, pen="0.3p,gray75", straight_line=True, **at)
        most = np.argsort(-np.abs(turn[listed]))[:NAMED]
        for t, x, name in zip(turn[listed][most], apart(turn[listed][most]), station[listed][most]):
            fig.plot(x=[t, x], y=[RING, RING + 0.09], pen="0.3p,%s" % colours.RED, straight_line=True, **at)
            right = np.sin(np.radians(x)) >= 0  # the names run outwards, from left to right
            fig.text(x=x, y=RING + 0.10, text=name, font="6p,%s,%s" % (G.FONT, colours.RED), no_clip=True,
                     angle=90 - x if right else 270 - x, justify="ML" if right else "MR", **at)  # fmt: skip
        for some, fill in ((turn[~listed], "black"), (turn[listed], colours.RED)):
            if len(some):
                fig.plot(x=some, y=np.full(len(some), RING), style="c0.16c", fill=fill, pen="0.2p,white", **at)

    with step.figure("orientation"):
        G.draw(cfg, draw, step.fig("orientation"), step.say)
