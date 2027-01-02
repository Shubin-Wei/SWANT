"""The averaging kernels of swant resolution (5_resolution/figures/averaging_kernels) at the node nearest the centre of the
array, a column for each of up to three depths (after Freissler et al. 2024):

above   the kernel summed over depth; circle: its diameter is the horizontal resolution
below   the kernel along the section A-A' through the node, per km of depth (its values are integrals over the layer
        of each node); ellipse: the horizontal resolution and, around the centre of the kernel in depth, its thickness
        (resolution.csv)

each relative to its maximum; cross: the node.  A line array: the sections alone, one below the other.
"""

import os

import h5py
import numpy as np

from .. import geo
from . import colours, maps
from . import gmt as G
from . import sections as S

DEPTHS = 3
AROUND = 2.5  # resolution lengths drawn on either side of the node
LIMITS = -0.5, 1.0  # white of colours.KERNEL lies at a third
LABEL = "Averaging kernel / its maximum"
MARK = "1.2p,%s" % colours.BLUE


def draw(cfg, data, stations, out, log=print):
    table = np.genfromtxt(os.path.join(data, "resolution.csv"), delimiter=",", names=True)
    with h5py.File(os.path.join(data, "centre_kernels.h5"), "r") as h:
        lon, lat, depths, layers = (h[k][()] for k in ("lon", "lat", "depth_km", "layer_km"))
        kernels, node = np.moveaxis(h["kernels"][()], 1, -1), h["node_lon_lat"][()]  # [node depth, lon, lat, depth]
    if lat[0] > lat[-1]:
        lat, kernels = lat[::-1], kernels[:, :, ::-1]
    here = table[np.isclose(table["lon"], node[0], atol=1e-5) & np.isclose(table["lat"], node[1], atol=1e-5)]
    some = np.unique(np.round(np.array([0.17, 0.5, 0.83]) * (len(depths) - 1)).astype(int))[:DEPTHS]
    rows = [here[np.isclose(here["depth_km"], depths[k], atol=1e-4)][0] for k in some]
    bottom = depths[0] + layers.sum()  # of the layer that the deepest node stands for
    scale = np.array(geo.km_per_degree(node[1]))
    half = AROUND * max(row["horizontal_resolution_km"] for row in rows)
    is_line = cfg["data"]["array"] == "line"
    line = through(node, scale, stations, 0.88 * half, lon, lat, is_line)
    length, at = maps.line_length(line), maps.line_length(("", line[1], node))
    (W, S_), (E, N) = node - half / scale, node + half / scale
    m = maps.Frame(stations, width=5.6, region=(W, E, S_, N))
    wide = S.WIDTH if is_line else m.width
    tall = min(S.height(length, bottom, wide), 4.5)
    gap = max(0.7, m.gap())
    turn = np.linspace(0, 2 * np.pi, 181)

    def make(cv, relief):
        cpt = cv.cpt("kernel", colours.KERNEL, *LIMITS)
        for i, (k, row) in enumerate(zip(some, rows)):
            x, y = (2.0, 60 - i * (tall + 0.5)) if is_line else (2.0 + i * (wide + gap), 60)
            left, bottom_one, name = is_line or i == 0, not is_line or i == len(some) - 1, "%g km" % depths[k]
            width, thick = row["horizontal_resolution_km"], row["depth_thickness_km"]
            if not is_line:
                cv.at(x, y + tall + 1.6)
                across = kernels[k].sum(axis=-1)
                m.ground(cv.fig, relief)
                picture = maps.image(lon, lat, across / across.max(), maps.hull_ring(m.lon, m.lat))
                cv.fig.grdimage(picture, cmap=cpt, nan_transparent=True, transparency=maps.OVER_RELIEF, **m.at)
                maps.section_marks(cv.fig, m, [line])
                m.finish(cv.fig, scale=i == 0, left=left, name=name)
                maps.section_names(cv.fig, m, [line])
                circle = node + width / 2 * np.c_[np.cos(turn), np.sin(turn)] / scale
                outline(cv.fig, circle.T, node, m.at)
            cv.at(x, y)
            density = kernels[k] / layers
            density = np.concatenate((density, density[..., -1:]), axis=-1) / density.max()
            model = lon, lat, np.r_[depths, bottom], density
            section = S.Section(line, model, None, LIMITS, "", name * is_line)
            S.picture(cv, section, cpt, length, wide, tall, bottom, False, bottom_one, left=left)
            ellipse = at + width / 2 * np.cos(turn), row["depth_centre_km"] + thick / 2 * np.sin(turn)
            frame = dict(region=[0, length, 0, bottom], projection="X%.3fc/-%.3fc" % (wide, tall))
            outline(cv.fig, ellipse, (at, depths[k]), frame)
            if i == 0 or not is_line:
                S.ends(cv.fig, wide, *(S.directions(*line[1:]) if is_line else ("A", "A'")), above=tall + 0.1)
        if not is_line:
            cv.at(2.0 + wide + gap, 60)
        place = "x%.3fc/-1.4c+w7c/0.28c+h+jTC+e" % (wide / 2)
        cv.colorbar(7.0, 8, 9, cmap=cpt, position=place, frame=["xa0.5f0.1+l%s" % LABEL])

    G.draw(cfg, make, out, log, region=None if is_line else m.region)


def outline(fig, curve, node, frame):
    fig.plot(x=curve[0], y=curve[1], pen=MARK, **frame)
    fig.plot(x=[node[0]], y=[node[1]], style="+0.25c", pen=MARK, no_clip=True, **frame)


def through(node, scale, stations, half, lon, lat, is_line):
    """The section A through the node along the longest direction of the array, half (km) to either side of it, inside
    the grid."""
    name, a, b = maps.section_lines(stations, line=is_line)[0]
    u = np.subtract(b, a) * scale
    u = half * u / np.hypot(*u) / scale
    return maps.clip_section_line((name, tuple(node - u), tuple(node + u)), lon, lat)
