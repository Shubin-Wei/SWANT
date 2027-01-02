"""Figures of swant azimuthal (5_azimuthal/figures), from its saved tables:

depth, period   maps of Vsv at the slice depths and of the phase velocity at every period, with sticks along the fast
                direction, as long as the anisotropy is strong (half peak to peak, in percent; the scale is in the lower
                right corner), at nodes where it is told from a false signal (as Kästle and Tilmann 2024, fig. 6)
residuals       relative travel-time residuals of every period, without and with azimuthal anisotropy
"""

import numpy as np

from ..inversion.project import grid_model
from ..inversion.run import PROJECT, read_table
from ..steps import STEPS
from . import colours, maps
from . import gmt as G
from . import inv_figures as F
from .axes import Panel, legend, line, segments

STICKS = 20  # along the longer side of a map, at most


def make(cfg, step):
    with step.figure("residuals"):
        residuals(cfg, step)
    model = read_table(step.path("model.csv"), ())
    if not model["interpretable"].any():
        step.say("  no fast-direction maps: no interpretable node")
        return
    sta = F.surfdata_stations(step.path(PROJECT))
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
    stride = max(1, int(np.ceil(max(len(lon), len(lat)) / STICKS)))
    strongest = max(1.0, float(np.ceil(np.nanpercentile(amp[mask], 95))))  # percent, one scale for all sheets
    take = np.zeros(mask.shape[:2], bool)
    take[::stride, ::stride] = True
    selected = F.slice_depths(cfg, levels) if name == "depth" else levels.tolist()
    for figure, values in F.sheets(name, selected):
        indices = [int(np.argmin(abs(levels - z))) for z in values]

        def overlay(i, cv, frame):
            k = indices[i]
            w, e, s, n = frame.region
            full = (e - w) * 0.06 / strongest  # degrees of longitude for 1 %
            x, y = np.meshgrid(lon, lat, indexing="ij")
            shown = take & mask[:, :, k]
            angle, half = np.radians(phi[:, :, k][shown]), amp[:, :, k][shown] * full / 2
            # on a Mercator map a degree of latitude is 1 / cos(latitude) times as long as one of longitude
            dx, dy = half * np.sin(angle), half * np.cos(angle) * np.cos(np.radians(y[shown]))
            if not len(half):
                cv.fig.text(
                    position="MC", text="No interpretable node", font="8p,%s" % G.FONT, fill="white", **frame.at
                )
                return
            lines = [([p - u, p + u], [q - t, q + t]) for p, q, u, t in zip(x[shown], y[shown], dx, dy)]
            sticks = segments(cv, "sticks%d" % i, lines)
            for pen in ("2.2p,white", "1p,black"):
                cv.fig.plot(data=sticks, pen=pen, **frame.at)
            length = strongest * full / (e - w) * frame.width  # cm
            key = dict(
                region=[0, frame.width, 0, frame.height], projection="X%.3fc/%.3fc" % (frame.width, frame.height)
            )
            right = frame.width - 0.95
            cv.fig.plot(x=[right - length, right], y=[0.3, 0.3], pen="1.3p,black", **key)
            cv.fig.text(
                x=right, y=0.3, text="%g %%" % strongest, justify="ML", offset="0.08c/0c", font="8p,%s" % G.FONT, **key
            )

        with step.figure(figure):
            maps.panels(
                cfg,
                [(lon, lat, v[:, :, k]) for k in indices],
                ["%.3g %s" % (levels[k], unit) for k in indices],
                sta,
                step.fig(figure),
                colours.VELOCITY,
                [maps.velocity_range(v[:, :, k][inside]) for k in indices],
                label,
                overlay=overlay,
                show_stations=False,
                relief=False,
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
