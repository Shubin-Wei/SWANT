"""Figures of swant maps (5_maps/figures), from the files in its data/; KIND: phase or group.

KIND_velocity.png    the velocity map of every period (at most MAX_MAPS), each with its own colour range, blank outside
                     the stations; above each its frequency or period and the number of paths (GMT)
KIND_resolution.png  the horizontal resolution of the same maps: two standard deviations of the Gaussian that fits the
                     averaging kernel of a node (Lin et al. 2008, fig. 11)
KIND_profile.png     a line array, in the place of both: velocity (a) and resolution (b) along the line for every period,
                     the short ones above (as Wang et al. 2019, fig. 7, and Qiu et al. 2021, fig. 7)
fit.png              against the period: (a) rms relative residual of the maps, (b) travel times, (c) median
                     resolution and median wavelength
"""

import numpy as np
from scipy.interpolate import NearestNDInterpolator, RegularGridInterpolator

from .. import geo
from ..inversion.project import grid_model
from ..inversion.run import read_table
from . import maps, style
from .inv_figures import _nice_range
from .style import plt, velocity_range

MAX_MAPS = 12  # three rows of four


def make(cfg, step):
    style.apply()
    dpi = int(cfg["plots"]["dpi"])
    table, fits = (read_table(step.path(name), ("velocity",)) for name in ("maps.csv", "fit.csv"))
    stations = np.loadtxt(step.path("stations.csv"), delimiter=",", skiprows=1)
    with step.figure("fit"):
        fit(fits, step.fig("fit"), dpi)
    for kind in np.unique(table["velocity"]):
        t, f = table[table["velocity"] == kind], fits[fits["velocity"] == kind]
        if cfg["data"]["array"] == "line":
            with step.figure("%s_profile" % kind):
                profile(t, f, kind, stations, step.fig("%s_profile" % kind), dpi)
        else:
            map_panels(cfg, step, t, f, kind, stations)


def map_panels(cfg, step, table, fits, kind, stations):
    by_period = style.by_period(1 / fits["period_s"].min())
    some = np.unique(np.linspace(0, len(fits) - 1, min(MAX_MAPS, len(fits))).round().astype(int))
    names = {k: dict(lon=lon, lat=lat) for k, (lon, lat) in enumerate(stations)}
    labels, layers = [], {"v_kms": [], "resolution_km": []}
    ranges, annots = {name: [] for name in layers}, {name: [] for name in layers}
    for period, paths in zip(fits["period_s"][some], fits["travel_times"][some]):
        t = table[table["period_s"] == period]
        nodes = np.flatnonzero(np.isfinite(t["resolution_km"]))
        value = "%.3g s" % period if by_period else "%.3g Hz" % (1 / period)
        labels.append("%s, %d paths" % (value, paths))
        for name in layers:
            z = t[name] if name == "v_kms" else filled(t["lon"], t["lat"], t[name])
            lo, hi = velocity_range(z[nodes]) if name == "v_kms" else _nice_range(*np.percentile(z[nodes], (2, 98)))
            layers[name].append((t["lon"], t["lat"], z))
            ranges[name].append((lo, max(hi, 1.001 * lo)))
            annots[name].append(maps.colorbar_ticks(*ranges[name][-1]))
    for name, figure, cpt, label in (
        ("v_kms", "velocity", style.VELOCITY, "%s velocity (km/s)" % kind.capitalize()),
        ("resolution_km", "resolution", style.AMOUNT, "Resolution (km)"),
    ):
        with step.figure("%s_%s" % (kind, figure), maps=True):
            maps.panels(
                cfg,
                layers[name],
                labels,
                names,
                step.fig("%s_%s" % (kind, figure)),
                cpt,
                ranges[name],
                annots[name],
                label,
                show_stations=True,
                log=step.say,
            )


def filled(lon, lat, z):
    """z with the value of the nearest node where it is NaN, so that the map reaches the hull of the stations."""
    ok = np.isfinite(z)
    return np.where(ok, z, NearestNDInterpolator(np.c_[lon, lat][ok], z[ok])(lon, lat))


def profile(table, fits, kind, stations, out, dpi):
    ((_, a, b),) = maps.section_lines({k: dict(lon=x, lat=y) for k, (x, y) in enumerate(stations)}, line=True)
    kx, ky = geo.km_per_degree(0.5 * (a[1] + b[1]))
    length = float(np.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky))
    s = np.linspace(0, 1, 400)
    points = np.c_[a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])]
    x = style.abscissa(1 / fits["period_s"])
    order, fine = np.argsort(x), np.geomspace(x.min(), x.max(), 300)  # between the periods: linear in log x
    by_period = style.by_period(1 / fits["period_s"].min())
    fig, axes = plt.subplots(2, 1, figsize=(9.5, 7.2), sharex=True, layout="constrained")
    along = ((stations[:, 0] - a[0]) * (b[0] - a[0]) * kx**2 + (stations[:, 1] - a[1]) * (b[1] - a[1]) * ky**2) / length
    for ax, name, cmap, label, title in (
        (
            axes[0],
            "v_kms",
            style.VELOCITY,
            "%s velocity (km/s)" % kind.capitalize(),
            "(a) %s velocity" % kind.capitalize(),
        ),
        (axes[1], "resolution_km", style.AMOUNT, "Resolution (km)", "(b) Horizontal resolution"),
    ):
        rows = []
        for period in fits["period_s"]:
            t = table[table["period_s"] == period]
            z = t[name] if name == "v_kms" else filled(t["lon"], t["lat"], t[name])
            lon, lat, _, v = grid_model(np.c_[t["lon"], t["lat"], np.zeros(len(t)), z])
            rows.append(RegularGridInterpolator((lon, lat), v[:, :, 0])(points))
        z = np.array([np.interp(np.log(fine), np.log(x[order]), column[order]) for column in np.array(rows).T]).T
        image = ax.pcolormesh(s * length, fine, z, cmap=cmap, shading="nearest", rasterized=True)
        ax.set_yscale("log")
        style.plain_log(ax.yaxis)
        ax.set_ylim((x.max(), x.min()) if by_period else (x.min(), x.max()))  # the short periods above
        ax.set_ylabel("Period (s)" if by_period else "Frequency (Hz)")
        ax.set_title(title, loc="left", fontsize=13)
        ax.plot(along, np.full(len(along), 1.0), "v", transform=ax.get_xaxis_transform(), ms=5, mfc="w", mec="k", mew=0.6,
            clip_on=False, zorder=5)  # fmt: skip
        fig.colorbar(image, ax=ax, pad=0.015, aspect=18, label=label)
    axes[1].set_xlabel("Distance along the line (km)")
    axes[0].set_xlim(0, length)
    style.save(fig, out, dpi)


def fit(fits, out, dpi):
    fig, axes = plt.subplots(3, 1, figsize=(6.8, 9.0), sharex=True, layout="constrained")
    for kind, color in (("phase", "k"), ("group", style.RED)):
        t = fits[fits["velocity"] == kind]
        if not len(t):
            continue
        x = style.abscissa(1 / t["period_s"]) if style.by_period(1 / fits["period_s"].min()) else 1 / t["period_s"]
        final = t["rms_rel_final_pct"]
        axes[0].plot(x, final, "o-", color=color, label="%s, map" % kind.capitalize())
        axes[1].plot(x, t["travel_times"], "o-", color=color, label=kind.capitalize())
        axes[2].plot(x, t["resolution_km"], "o-", color=color, label="%s, resolution" % kind.capitalize())
        axes[2].plot(x, t["wavelength_km"], "--", color=color, lw=1.2, label="%s, wavelength" % kind.capitalize())
    for ax, label, title in zip(
        axes,
        ("Rms relative residual (%)", "Travel times", "Distance (km)"),
        ("(a) Fit of the maps", "(b) Data", "(c) Median resolution and wavelength"),
    ):
        ax.set_ylabel(label)
        ax.set_title(title, loc="left", fontsize=13)
        ax.set_ylim(0, 1.25 * ax.get_ylim()[1])
        ax.legend(ncol=2, loc="upper center")
    style.freq_axis(axes[2], 1 / fits["period_s"], top=False)
    style.save(fig, out, dpi)
