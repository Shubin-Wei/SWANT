"""Figures of swant joint (5_joint/figures), from the files in its data/:

vs_model             the one Vs for both waves: depth slices, or the section along a line array, drawn as those of swant inv
anisotropy           an areal array: maps of Vsv (above) and of the radial anisotropy (below), a column for each depth, up
                     to three in a figure (anisotropy_2 ...)
anisotropy_sections  the same along the sections of swant inv, the anisotropy below Vsv

The radial anisotropy is 200 (Vsh - Vsv) / (Vsh + Vsv) in percent (anisotropy_percent of anisotropic_model.csv): positive,
red, where horizontally polarized shear waves are the faster ones.  How well each model fits the data is in data/fit.csv.

And of swant checker --joint (5_checker_joint_*/figures), drawn as those of swant checker:

pattern_<case>       the input and the recovered perturbations of Vsv and Vsh / Vsv, for the pattern in both, in Vsv only
                     and in Vsh / Vsv only: what appears in the other one is the leakage (its share: recovery.csv)
"""

import numpy as np

from ..inversion.joint_checker import CASES, PARAMETERS
from ..inversion.project import grid_model
from . import checker_figures, colours, maps
from . import inv_figures as F
from .sections import Section, sections

COLUMNS = 3  # depths in one figure of maps
ANISOTROPY = "Radial anisotropy (%)"


def make(cfg, step):
    sta = F.inversion_stations(cfg)
    one, two = (
        np.genfromtxt(step.path(name), delimiter=",", names=True) for name in ("vs_model.csv", "anisotropic_model.csv")
    )
    one, two = (a[(a["depth_km"] < a["depth_km"].max()) & F.drawn(cfg, a["depth_km"])] for a in (one, two))
    grid = lambda a, column: grid_model(np.c_[a["lon"], a["lat"], a["depth_km"], a[column]])
    vs, vsv, anisotropy = grid(one, "vs_kms"), grid(two, "vsv_kms"), grid(two, "anisotropy_percent")
    is_line = cfg["data"]["array"] == "line"
    lines = F.tracks(cfg, sta, vs)
    velocity = lambda model: cfg["plots"]["vs_range_kms"] or F.velocity_range(model, sta, is_line)
    if is_line:
        with step.figure("vs_model"):
            rows = [Section(ln, vs, colours.VELOCITY, velocity(vs), "Vs (km/s)") for ln in lines]
            sections(cfg, rows, sta, step.fig("vs_model"), log=step.say)
    else:
        F.slices(cfg, step, vs, sta, name="vs_model")
    inside = F._inside(sta, *anisotropy[:2], len(anisotropy[2]), is_line)
    half = maps.rounded_range(0.0, max(0.1, float(np.percentile(np.abs(anisotropy[3][inside]), 98))))[1]
    if not is_line:
        anisotropy_maps(cfg, step, vsv, anisotropy, half, sta)
    if is_line or cfg["plots"]["sections"]:
        with step.figure("anisotropy_sections"):
            rows = [
                Section(ln, *look)
                for ln in lines
                for look in (
                    (vsv, colours.VELOCITY, velocity(vsv), "Vsv (km/s)"),
                    (anisotropy, colours.ANISOTROPY, (-half, half), ANISOTROPY),
                )
            ]
            sections(cfg, rows, sta, step.fig("anisotropy_sections"), contours=False, log=step.say)


def anisotropy_maps(cfg, step, vsv, anisotropy, half, sta):
    lon, lat, dep, v = vsv
    inside = F._inside(sta, lon, lat, 1, False)[:, :, 0]
    for figure, depths in F.sheets("anisotropy", F.slice_depths(cfg, dep), COLUMNS):
        ks = [int(np.argmin(np.abs(dep - z))) for z in depths]
        layers = [(lon, lat, values[:, :, k]) for values in (v, anisotropy[3]) for k in ks]
        names = ["%s, %g km" % (quantity, z) for quantity in ("Vsv", "Anisotropy") for z in depths]
        looks = [(colours.VELOCITY, maps.velocity_range(v[:, :, k][inside]), "Vsv (km/s)") for k in ks]
        looks += [(colours.ANISOTROPY, (-half, half), ANISOTROPY)] * len(ks)
        with step.figure(figure):
            maps.panels(
                cfg,
                layers,
                names,
                sta,
                step.fig(figure),
                *map(list, zip(*looks)),
                ncol=len(ks),
                relief=False,
                log=step.say,
            )


def checker(cfg, step):
    """The figures of swant checker --joint."""
    quantities = [(name, 3 + 2 * k, 4 + 2 * k) for k, name in enumerate(PARAMETERS.values())]
    for case in CASES:
        m = np.loadtxt(step.path("model_%s.csv" % case), delimiter=",", skiprows=1, ndmin=2)
        name = "pattern_" + case
        with step.figure(name):
            checker_figures.draw(cfg, step, name, m, quantities, "@~D@~Vsv, @~D@~(Vsh/Vsv) (%)", most=4)
