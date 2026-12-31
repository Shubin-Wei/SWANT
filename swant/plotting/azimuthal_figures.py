"""GMT depth and period maps, and residuals of swant azimuthal, from its saved tables."""

import numpy as np

from ..inversion.project import grid_model
from ..inversion.run import PROJECT, read_table
from ..steps import STEPS
from . import colours, maps
from . import gmt as G
from . import inv_figures as F
from .axes import Panel, legend, line


def make(cfg, step):
    with step.figure("residuals"):
        residuals(cfg, step)
    depth = read_table(step.path("depths.csv"), ())
    if not depth["distinguishable"].any():
        step.say("  no fast-direction maps: no depth distinguishes signal from false signal")
        return
    sta = F.surfdata_stations(step.path(PROJECT))
    model = read_table(step.path("model.csv"), ())
    model = model[
        (model["depth_km"] < model["depth_km"].max())
        & F.drawn(cfg, model["depth_km"], folder=STEPS["azimuthal"].folder)
    ]
    periods = read_table(step.path("period_maps.csv"), ())
    draw_maps(cfg, step, model, "depth", "depth_km", "vsv_kms", "Vsv (km/s)", "km", sta)
    draw_maps(cfg, step, periods, "period", "period_s", "phase_kms", "Phase velocity (km/s)", "s", sta)


def draw_maps(cfg, step, table, name, level, velocity, label, unit, sta):
    def grid(column):
        return grid_model(np.c_[table["lon"], table["lat"], table[level], table[column]])

    lon, lat, levels, v = grid(velocity)
    amp, phi, mask = (grid(key)[3] for key in ("strength_percent", "fast_direction_deg", "interpretable"))
    inside = F._inside(sta, lon, lat, 1, False)[:, :, 0]
    mask = mask.astype(bool) & inside[:, :, None]
    # Draw at most about 18 x 18 sticks per panel, with the same scale on all panels of a sheet.
    stride = max(1, int(np.ceil(max(len(lon), len(lat)) / 18)))
    selected = F.slice_depths(cfg, levels) if name == "depth" else levels.tolist()
    if name == "depth" and not cfg["plots"]["slice_depths_km"]:
        # Keep a distinguishable depth visible when the usual evenly spaced
        # selection happens to omit all of them.
        available = levels[mask.any(axis=(0, 1))]
        if available.size and not np.isin(selected, available).any():
            k = int(np.argmin(abs(np.asarray(selected) - available[0])))
            selected[k] = float(available[0])
            selected.sort()
    for figure, values in F.sheets(name, selected):
        indices = [int(np.argmin(abs(levels - z))) for z in values]
        layers = [(lon, lat, v[:, :, k]) for k in indices]
        titles = ["%.4g %s" % (levels[k], unit) for k in indices]
        limits = [maps.velocity_range(v[:, :, k][inside]) for k in indices]
        strength_max = max(1.0, float(np.nanpercentile(amp[mask], 95))) if mask.any() else 1.0

        def overlay(i, cv, frame):
            k = indices[i]
            w, e, s, n = frame.region
            # Mercator has a constant horizontal scale in longitude and
            # a vertical scale proportional to sec(latitude).
            length_deg = (e - w) * 0.05 / strength_max
            x, y = np.meshgrid(lon, lat, indexing="ij")
            take = np.zeros(x.shape, bool)
            take[::stride, ::stride] = True
            take &= mask[:, :, k]
            angle = np.radians(phi[:, :, k][take])
            a = amp[:, :, k][take] * length_deg / 2
            dx = a * np.sin(angle)
            dy = a * np.cos(angle) * np.cos(np.radians(y[take]))
            if a.size:
                path = cv.tmp + "/azimuthal_sticks.txt"
                with open(path, "w") as fh:
                    for x0, y0, u, v0 in zip(x[take], y[take], dx, dy):
                        fh.write(">\n%.9g %.9g\n%.9g %.9g\n" % (x0 - u, y0 - v0, x0 + u, y0 + v0))
                cv.fig.plot(data=path, pen="0.8p,black", **frame.at)
            if not mask[:, :, k].any():
                cv.fig.text(
                    position="TC",
                    text="Signal indistinguishable",
                    justify="TC",
                    offset="0c/-0.12c",
                    font="8p,Helvetica,black",
                    fill="white",
                    **frame.at,
                )
                return
            # Near the bottom of the map, inside its frame.
            y0 = s + 0.03 * (n - s)
            x0 = w + 0.12 * (e - w)
            half = length_deg / 2
            cv.fig.plot(x=[x0 - half, x0 + half], y=[y0, y0], pen="1.3p,black", **frame.at)
            cv.fig.text(
                x=x0 + half,
                y=y0,
                text="1% (half peak-to-peak)",
                justify="ML",
                offset="0.08c/0c",
                font="7p,Helvetica,black",
                fill="white",
                **frame.at,
            )

        with step.figure(figure):
            maps.panels(
                cfg,
                layers,
                titles,
                sta,
                step.fig(figure),
                colours.velocity(cfg),
                limits,
                label,
                overlay=overlay,
                log=step.say,
            )


def residuals(cfg, step):
    r = read_table(step.path("residuals.csv"), ())
    periods = np.unique(r["period_s"])
    rms = [
        np.array(
            [
                100 * np.sqrt(np.mean((r[key][r["period_s"] == t] / r["observed_s"][r["period_s"] == t] - 1) ** 2))
                for t in periods
            ]
        )
        for key in ("isotropic_s", "anisotropic_s")
    ]

    def draw(cv, relief):
        fig = cv.fig
        ax = Panel((0.9 * periods[0], 1.1 * periods[-1]), (0, max(1e-6, 1.25 * max(q.max() for q in rms))), 10, 6)
        for a, pen in zip(rms, ("1.5p,gray40", "1.5p," + colours.RED)):
            fig.plot(x=periods, y=a, pen=pen, **ax.at)
            fig.plot(x=periods, y=a, style="c0.12c", fill=pen.split(",")[1], **ax.at)
        ax.frame(fig, "Period (s)", "Relative travel-time residual RMS (%)")
        legend(ax, fig, [line("1.5p,gray40", "Isotropic"), line("1.5p," + colours.RED, "Azimuthal")], "TL")

    G.draw(cfg, draw, step.fig("residuals"), step.say)
