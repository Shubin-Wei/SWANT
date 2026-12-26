"""Figures of swant joint (5_joint/figures), from the files in its data/:

fit.png         does the data need anisotropy: the relative travel-time residuals of each period, their rms (top) and
                their mean, predicted - observed (bottom), of each wave inverted alone, of one Vs for both waves and of
                Vsv with Vsh / Vsv
vs_model.png    the one Vs: depth slices, or the section along a line array, drawn as those of swant inv (GMT)
anisotropy.png  Vsh / Vsv: depth slices, blank outside the stations as those of swant inv, the dashed line bounds the
                area where both waves have data, small gaps left out (GMT); a line array: the section along the line,
                below it the DWS of the two waves, which shows how much each says at a place.  Grey contours: 3 % from 1, the
                size of the apparent anisotropy that velocity steps between the nodes make in an isotropic medium

and of swant checker --joint (5_checker_joint_*/figures):

recovery.png    against depth, the share of the amplitude of the pattern found in Vsv and in Vsh / Vsv, for the pattern in
                both, in Vsv only and in Vsh / Vsv only: 1 is right for a parameter that has the pattern (solid line), 0
                for one that has not (dashed: the leakage); a line array: mean and range of the four phases
pattern_<case>.png  the input and the recovered perturbations of both parameters: maps at three depths, or sections along
                a line array (GMT)
"""

import re

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import binary_closing

from .. import geo
from ..inversion.joint_checker import CASES, PARAMETERS
from . import inv_figures as F
from . import maps, style
from .style import plt

APPARENT = 0.03  # docs/howto/joint_inversion.md, what not to interpret
SERIES = (
    ("alone", "Each wave alone", "k", "s"),
    ("one_vs", "One Vs", style.GREY, "^"),
    ("anisotropic", "Vsv and Vsh/Vsv", style.RED, "o"),
)


def make(cfg, step):
    style.apply()
    dpi = int(cfg["plots"]["dpi"])
    with step.figure("fit"):
        fit(_table(step.path("fit.csv")), step.fig("fit"), dpi)
    sta = F.inversion_stations(cfg)
    one, two = (
        np.genfromtxt(step.path(name), delimiter=",", names=True) for name in ("vs_model.csv", "anisotropic_model.csv")
    )
    one, two = (a[a["depth_km"] < a["depth_km"].max()] for a in (one, two))  # not the fixed half-space
    draw = line if cfg["data"]["array"] == "line" else areal
    draw(cfg, step, one, two, sta, dpi)


def _table(path):
    return np.genfromtxt(path, delimiter=",", names=True, dtype=None, encoding="utf-8")


def _grid(a, column):
    return F.grid_model(np.c_[a["lon"], a["lat"], a["depth_km"], a[column]])


def _limit(gamma):
    """Half the colour range of Vsh / Vsv: 98 % of the values, in steps of 5 %."""
    return 0.05 * max(1, float(np.ceil(np.nanpercentile(np.abs(gamma - 1), 98) / 0.05 - 1e-9)))


def fit(table, out, dpi):
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.6), sharey="row", sharex="col", layout="constrained")
    for wave, (ax, bx), label in zip(("rayleigh", "love"), axes.T, "ab"):
        rows = table[(table["wave"] == wave) & (table["period_s"] != "all")]
        f = 1 / rows["period_s"].astype(float)
        for name, text, color, marker in SERIES:
            for q, kind in ((ax, "rms_"), (bx, "mean_")):
                q.plot(style.abscissa(f), rows[kind + name], marker + "-", color=color, ms=5.5, label=text)
        ax.set_title("(%s) %s waves" % (label, wave.title()), loc="left", fontsize=13)
        bx.axhline(0, color="0.6", lw=0.8, zorder=0)
        style.freq_axis(bx, f, top=False)
    axes[0, 0].set_ylim(0)
    axes[0, 0].set_ylabel("Residual, rms (%)")
    axes[1, 0].set_ylabel("Mean, predicted \u2212 observed (%)")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncol=3)
    style.save(fig, out, dpi)


def areal(cfg, step, one, two, sta, dpi):
    lon, lat, dep, vs = _grid(one, "vs_kms")
    inside = F._inside(sta, lon, lat, len(dep), False)
    with step.figure("vs_model", maps=True):
        F.slices(cfg, step, lon, lat, dep, vs, inside[:, :, 0], sta, None, name="vs_model")
    gamma = _grid(two, "vsh_vsv")[3]
    seen = np.minimum(_grid(two, "dws_rayleigh")[3], _grid(two, "dws_love")[3]) > 0
    seen = binary_closing(np.pad(seen, ((1, 1), (1, 1), (0, 0)), "edge"), np.ones((3, 3, 1)))[1:-1, 1:-1]  # small gaps
    depths = F.slice_depths(cfg, dep)
    at = [int(np.argmin(np.abs(dep - z))) for z in depths]
    x, y = (q.ravel() for q in np.meshgrid(lon, lat, indexing="ij"))
    ring = maps.hull_ring([s["lon"] for s in sta.values()], [s["lat"] for s in sta.values()])

    def overlay(k, cv, R, J):
        values = maps._image(x, y, gamma[:, :, at[k]].ravel(), ring)
        for level in (1 - APPARENT, 1 + APPARENT):
            if float(values.min()) < level < float(values.max()):
                cv.fig.grdcontour(values, levels=[level], pen="0.4p,gray35", region=R, projection=J)
        data = maps._image(x, y, seen[:, :, at[k]].ravel().astype(float), ring)
        if float(data.min()) < 0.5 < float(data.max()):
            cv.fig.grdcontour(data, levels=[0.5], pen="1p,black,-", region=R, projection=J)

    half = _limit(gamma[inside])
    tick = 0.05 if half < 0.16 else 0.1 if half < 0.31 else 0.2
    with step.figure("anisotropy", maps=True):
        maps.panels(
            cfg,
            [(x, y, gamma[:, :, k].ravel()) for k in at],
            ["%g km" % z for z in depths],
            sta,
            step.fig("anisotropy"),
            maps.G.CHECK_CPT,
            (1 - half, 1 + half),
            "a%gf%g" % (tick, tick / 5),
            "Vsh/Vsv",
            show_stations=True,
            overlay=overlay,
            reverse=True,
            log=step.say,
        )


def line(cfg, step, one, two, sta, dpi):
    lon, lat, dep, vs = _grid(one, "vs_kms")
    track = maps.clip_section_line(maps.section_lines(sta, line=True)[0], lon, lat)
    inside = F._inside(sta, lon, lat, len(dep), True)
    vr = cfg["plots"]["vs_range_kms"] or F._nice_range(*np.nanpercentile(vs[inside], (2, 98)))
    with step.figure("vs_model", maps=True):
        maps.sections(cfg, (lon, lat, dep, vs), sta, [track], vr, step.fig("vs_model"), log=step.say)
    _, a, b = track
    length = maps.line_length(track)
    ve = maps.exaggeration(length, dep[-1])
    s, z = np.linspace(0, 1, 400), np.linspace(0, dep[-1], 200)
    points = np.array([(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), d) for d in z for t in s])
    section = lambda column: RegularGridInterpolator((lon, lat, dep), _grid(two, column)[3])(points).reshape(200, 400)
    height = 9 * dep[-1] * ve / length
    fig, axes = plt.subplots(3, 1, figsize=(10.4, 3 * height + 2.4), sharex=True, layout="constrained")
    kx, ky = geo.km_per_degree(0.5 * (a[1] + b[1]))
    u = np.array([(b[0] - a[0]) * kx, (b[1] - a[1]) * ky])
    along = [((q["lon"] - a[0]) * kx * u[0] + (q["lat"] - a[1]) * ky * u[1]) / np.hypot(*u) for q in sta.values()]
    gamma = section("vsh_vsv")
    half = _limit(_grid(two, "vsh_vsv")[3][inside])
    draw = dict(shading="gouraud", rasterized=True)
    image = axes[0].pcolormesh(s * length, z, gamma, cmap="RdBu", vmin=1 - half, vmax=1 + half, **draw)
    axes[0].contour(s * length, z, gamma, levels=[1 - APPARENT, 1 + APPARENT], colors="0.35", linewidths=0.7)
    fig.colorbar(image, ax=axes[0], label="Vsh/Vsv", extend="both", pad=0.015, aspect=12)
    seen = [np.log10(np.maximum(section("dws_" + w), 1e-30)) for w in ("rayleigh", "love")]
    top = max(q.max() for q in seen)
    for ax, q in zip(axes[1:], seen):
        image = ax.pcolormesh(s * length, z, q, cmap="viridis", vmin=top - 2, vmax=top, **draw)
    fig.colorbar(image, ax=axes[1:], label="DWS (log$_{10}$)", extend="min", pad=0.015, aspect=24)
    titles = ("(a) Vsh/Vsv", "(b) DWS of the Rayleigh waves", "(c) DWS of the Love waves")
    for ax, title in zip(axes, titles):
        ax.plot(along, np.zeros(len(along)), "v", ms=5, mfc="white", mec="k", mew=0.6, clip_on=False, zorder=5)
        ax.set_xlim(0, length)
        ax.set_ylim(dep[-1], 0)
        ax.set_ylabel("Depth (km)")
        ax.set_title(title, loc="left", fontsize=13)
    if ve > 1:
        axes[0].set_title("V.E. %g:1" % ve, loc="right", fontsize=11)
    axes[-1].set_xlabel("Distance along the line (km)")
    style.save(fig, step.fig("anisotropy"), dpi)


def checker(cfg, step):
    """The figures of swant checker --joint."""
    style.apply()
    flip = re.search(r"_flip(.+)km$", step.folder)
    flip = float(flip[1]) if flip else None
    with step.figure("recovery"):
        recovery(_table(step.path("recovery.csv")), flip, step.fig("recovery"), int(cfg["plots"]["dpi"]))
    sta = F.inversion_stations(cfg)
    draw = pattern_line if cfg["data"]["array"] == "line" else pattern_maps
    for case in CASES:
        m = np.loadtxt(step.path("model_%s.csv" % case), delimiter=",", skiprows=1, ndmin=2)
        with step.figure("pattern_" + case, maps=True):
            draw(cfg, step, "pattern_" + case, m, sta, flip)


def recovery(table, flip, out, dpi):
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 4.6), sharex=True, sharey=True, layout="constrained")
    titles = ("(a) Pattern in both", "(b) Pattern in Vsv only", "(c) Pattern in Vsh/Vsv only")
    for ax, (case, true), title in zip(axes, CASES.items(), titles):
        for value in (0, 1):
            ax.axvline(value, color="0.6", lw=0.8, zorder=0)
        if flip is not None:
            ax.axhline(flip, color="0.6", lw=0.8, ls=":", zorder=0)
        for (parameter, name), pattern, color, marker in zip(PARAMETERS.items(), true, ("k", style.RED), "so"):
            t = table[(table["case"] == case) & (table["parameter"] == parameter)]
            ax.plot(t["slope"], t["depth_km"], marker + ("-" if pattern else "--"), color=color, ms=5.5, label=name)
            if np.any(t["slope_min"] < t["slope_max"]):  # more than one phase of the pattern
                ax.fill_betweenx(t["depth_km"], t["slope_min"], t["slope_max"], color=color, alpha=0.15, lw=0)
        ax.set_title(title, loc="left", fontsize=13)
    axes[0].set_ylabel("Depth (km)")
    axes[0].invert_yaxis()
    axes[1].set_xlabel("Recovered share of the pattern's amplitude")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncol=2)
    style.save(fig, out, dpi)


PERTURBATION = "@~D@~Vsv, @~D@~(Vsh/Vsv) (%)"


def _colour_limit(m):
    return 5 * float(np.ceil(np.abs(m[:, (3, 5)]).max() / 5 - 0.01))


def pattern_maps(cfg, step, name, m, sta, flip):
    """Rows: Vsv, Vsh / Vsv; columns: the input (above and below --flip-depth), the recovered ones at three depths."""
    dep = np.unique(m[:, 2])
    slices = F.slice_depths(cfg, dep)
    slices = [slices[i] for i in np.unique(np.linspace(0, len(slices) - 1, 3).round().astype(int))]
    inputs = [dep[0]] if flip is None else [dep[0], dep[-1]]
    layers, labels = [], []
    for true, found, text in ((3, 4, "Vsv"), (5, 6, "Vsh/Vsv")):
        for column, depths, kind in ((true, inputs, " input"), (found, slices, "")):
            for z in depths:
                k = np.abs(m[:, 2] - z) < 1e-4
                layers.append((m[k, 0], m[k, 1], m[k, column]))
                labels.append("%s%s%s" % (text, kind, "" if kind and flip is None else ", %g km" % z))
    r = _colour_limit(m)
    maps.panels(
        cfg,
        layers,
        labels,
        sta,
        step.fig(name),
        maps.G.CHECK_CPT,
        (-r, r),
        "a%gf%g" % (r / 2, r / 10),
        PERTURBATION,
        ncol=len(layers) // 2,
        show_stations=True,
        reverse=True,
        log=step.say,
    )


def pattern_line(cfg, step, name, m, sta, flip):
    models = [F.grid_model(np.c_[m[:, :3], m[:, k]]) for k in (3, 4, 5, 6)]
    track = maps.clip_section_line(maps.section_lines(sta, line=True)[0], *models[0][:2])
    r = _colour_limit(m)
    maps.sections(
        cfg,
        models,
        sta,
        [track] * 4,
        (-r, r),
        step.fig(name),
        cpt=maps.G.CHECK_CPT,
        reverse=True,
        label=PERTURBATION,
        contours=False,
        titles=["Vsv, input", "Vsv, recovered", "Vsh/Vsv, input", "Vsh/Vsv, recovered"],
        log=step.say,
    )
