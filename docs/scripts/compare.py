"""What the figures of the documents share: maps of a reference, of SWANT and of their difference side by side, reading the
stations and the settings of a run, and the conversion to SVG."""

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

from swant import api, config
from swant.plotting import colours, maps
from swant.plotting import gmt as G

FIGURES = Path(__file__).parents[1] / "figures"
SETTINGS = config.defaults()  # of figures that belong to no run


def stations(cfg):
    """The stations of a run, from its correlations, as the plots of SWANT take them."""
    pairs = api.read_correlations(result(cfg, "2_cc", "stack.h5")).pairs
    return {str(p["sta" + k]): dict(lon=p["lon" + k], lat=p["lat" + k]) for k in "12" for p in pairs}


def result(cfg, folder, name):
    """A result file, read as a file: the records of old runs need not be there."""
    return Path(cfg["output_dir"], folder, "data", name)


def run(path):
    """The configuration of a run and its stations, drawn without relief."""
    cfg = api.load_config(path)
    cfg["plots"]["relief"] = None
    return cfg, stations(cfg)


def svg(out, pages=None):
    """out.pdf -> docs/figures/NAME.svg; the PDF and PNG are kept."""
    to = FIGURES / (pages or Path(out).name + ".svg")
    to.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftocairo", "-svg", out + ".pdf", to], check=True)
    print("%s  %d kB" % (to, to.stat().st_size // 1000))


@dataclass
class Row:
    """One row of maps: the reference as a function (lon, lat) of its values, SWANT on its nodes (lon, lat, v [lon,
    lat]), the colours and range of both, those of the difference."""

    name: str
    reference: object
    found: tuple
    table: object
    limits: tuple
    label: str
    difference: tuple = (-20, 20)
    difference_label: str = "Difference (%)"
    relative: bool = False  # the difference in percent of the reference


def compare(cfg, rows, places, out, names=("True", "SWANT", "Difference")):
    """One Row below the other, with a colour bar for the first two maps and one for the difference."""
    m = maps.Frame(places, box=(5.0, 5.0))
    ring = maps.hull_ring(m.lon, m.lat)
    gap, bar = 0.9, 2.1  # cm
    left = (1.8, 1.8 + m.width + gap, 1.8 + 2 * m.width + gap + bar)

    def make(cv, relief):
        for r, row in enumerate(rows):
            y = 1.0 + (len(rows) - 1 - r) * (m.height + 0.35)
            ours = maps.image(*row.found, ring)
            theirs = ours.copy(
                data=np.where(np.isfinite(ours), row.reference(*np.meshgrid(ours.lon, ours.lat)), np.nan)
            )
            apart = 100 * (ours / theirs - 1) if row.relative else ours - theirs
            both = cv.cpt("both%d" % r, row.table, *row.limits)
            own = (
                colours.ANISOTROPY if row.table is colours.ANISOTROPY else colours.CHANGE
            )  # the same sign, the same colour
            change = cv.cpt("change%d" % r, own, *row.difference)
            for c, (grid, cpt) in enumerate(((theirs, both), (ours, both), (apart, change))):
                fig = cv.at(left[c], y)
                m.ground(fig, relief)
                fig.grdimage(xr.DataArray(grid), cmap=cpt, nan_transparent=True,
                             transparency=maps.OVER_RELIEF if relief else None, **m.at)  # fmt: skip
                m.finish(fig, scale=r == c == 0, left=c == 0, bottom=r == len(rows) - 1, name=row.name)
                if r == 0:
                    fig.text(
                        position="TC", text=names[c], font="10p,%s" % G.BOLD, offset="0c/0.45c", no_clip=True, **m.at
                    )
                if c:
                    limits, label = (row.limits, row.label) if c == 1 else (row.difference, row.difference_label)
                    place = "x%.3fc/%.3fc+w%.2fc/0.28c+jML+e" % (m.width + 0.25, m.height / 2, 0.85 * m.height)
                    cv.colorbar(0.85 * m.height, 8, 9, cmap=cpt, position=place,
                                frame=["x%s+l%s" % (G.ticks(*limits), label)])  # fmt: skip

    return G.draw(cfg, make, out, region=m.region)
