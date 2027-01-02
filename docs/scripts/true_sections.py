"""The true model of swant example and the result of SWANT along the sections of a run.

python docs/scripts/true_sections.py CONFIG OUT NAME

OUT: where the figure is kept as PDF and PNG, without the ending; docs/figures/NAME.svg is made from it.
"""

import sys

import compare
import numpy as np

from swant import api, example, example_model
from swant.plotting import colours, maps, sections

LIMITS, DEEPEST = (0.6, 3.4), 3.0  # km/s, km


def rows(cfg, places):
    """For each section the true model and the result."""
    lon, lat, depth, values = api.read_model(cfg)
    down = depth <= DEEPEST
    found = (lon, lat, depth[down], values["vs_kms"][:, :, down])
    x = np.arange(-9, 9.05, 0.1)  # km, finer than the structures
    z = np.linspace(0, DEEPEST, 61)
    X, Y = np.meshgrid(x, x, indexing="ij")
    true = (*example.lonlat(x, x), z, example_model.vs(X[..., None], Y[..., None], z))
    given = cfg["plots"]["section_lines"]
    line = cfg["data"]["array"] == "line"
    ends = [(name, e[:2], e[2:]) for name, e in zip("AB", given)] if given else maps.section_lines(places, line=line)
    return [
        sections.Section(end, model, colours.VELOCITY, LIMITS, "Vs (km/s)", name)
        for end in ends
        for model, name in ((true, "True"), (found, "SWANT"))
    ]


if __name__ == "__main__":
    config, out, name = sys.argv[1:]
    cfg, places = compare.run(config)
    sections.sections(cfg, rows(cfg, places), places, out, where=cfg["data"]["array"] != "line", contours=False)
    compare.svg(out, name + ".svg")
