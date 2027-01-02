"""Figures of swant twostep (5_twostep/figures), drawn solely from its data/:

vs_model_1d  1-D starting model and final Vs profiles at inverted nodes
slices       Vs at up to six depths, each with its own colour range
sections     Vs along the two principal directions of the station distribution
residuals    map of the 1-D fit relative RMS residual (%) at each inverted node
"""

import numpy as np

from ..inversion.project import VS, grid_model
from ..inversion.run import read_table
from . import colours, inv_curves, inv_figures, maps
from .sections import Section, sections


def _drawn(cfg, step, depth):
    curve = read_table(step.path("start_fit.csv"), ("velocity",))
    phase = curve["velocity"] == "phase"
    curve = curve[phase] if phase.any() else curve
    half = float((curve["period_s"] * curve["v_average_kms"]).max()) / 2
    nodes = np.unique(depth)
    return depth <= max(half, *nodes[:2], *(cfg["plots"]["slice_depths_km"] or ())) + 1e-6


def make(cfg, step):
    dpi = int(cfg["plots"]["dpi"])
    name = VS[cfg["data"]["wave"]]
    with step.figure("vs_model_1d"):
        inv_curves.start_model(step, dpi, name, lambda z: _drawn(cfg, step, z))
    lon_lat = np.loadtxt(step.path("stations.csv"), delimiter=",", skiprows=1, ndmin=2)
    sta = {k: dict(lon=float(lon), lat=float(lat)) for k, (lon, lat) in enumerate(lon_lat)}
    a = np.loadtxt(step.path("vs_model.csv"), delimiter=",", skiprows=1)
    a = a[a[:, 2] < a[:, 2].max()]
    a = a[_drawn(cfg, step, a[:, 2])]
    model = grid_model(a[:, :4])
    inv_figures.slices(cfg, step, model, sta)
    if cfg["plots"]["sections"]:
        with step.figure("sections"):
            limits = cfg["plots"]["vs_range_kms"] or inv_figures.velocity_range(model, sta, False)
            rows = [
                Section(ln, model, colours.VELOCITY, limits, "%s (km/s)" % name)
                for ln in inv_figures.tracks(cfg, sta, model)
            ]
            sections(cfg, rows, sta, step.fig("sections"), log=step.say)
        with step.figure("sections_change"):
            inv_figures.changes(cfg, model, sta, name, step.fig("sections_change"), step.say)
    with step.figure("residuals"):
        _residuals_map(cfg, step, model[:2], sta)


def _residuals_map(cfg, step, grid_lon_lat, sta):
    lon, lat = grid_lon_lat
    tab = read_table(step.path("point_residuals.csv"), ())
    field = np.full((len(lon), len(lat)), np.nan)
    if len(tab):
        i = np.searchsorted(lon, np.round(tab["lon"], 6))
        j = np.searchsorted(lat, np.round(tab["lat"], 6))
        field[i, j] = tab["rms_rel_final_pct"]
    vals = field[np.isfinite(field)]
    hi = float(np.percentile(vals, 98)) if vals.size else 1.0
    limits = maps.rounded_range(0.0, max(hi, 0.1))
    maps.panels(
        cfg,
        [(lon, lat, field)],
        ["1-D fit RMS"],
        sta,
        step.fig("residuals"),
        [colours.RESOLUTION],
        [limits],
        "Relative RMS residual (%)",
        ncol=1,
        log=step.say,
    )
