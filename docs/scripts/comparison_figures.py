"""The figures of the pages "Results compared" that no example draws itself.

python docs/scripts/comparison_figures.py                      recovery.png, period_maps.png: the numbers below, printed
                                                               by the scripts of the examples named beside them
python docs/scripts/comparison_figures.py RUNS PUBLISHED       published_*.png: RUNS, the folder with the results
                                                               of southern Tibet in rayleigh/ and love/; PUBLISHED, that with
                                                               Model_Vs and Model_RA of doi:10.5281/zenodo.18767697
"""

import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import ConvexHull, Delaunay

from swant import api
from swant.plotting import style as T

OUT = Path(__file__).parents[1] / "comparison" / "figures"
T.apply(9)

# array and wave: depth (km), correlation with the true change of Vs, share of its amplitude
RECOVERY = {
    "Rayleigh, 36 stations": (  # examples/quick, SWANT 4.1.0
        (0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.5),
        (0.80, 0.83, 0.79, 0.71, 0.81, 0.80, 0.65),
        (0.49, 0.60, 0.63, 0.74, 0.70, 0.64, 0.49),
    ),
    "Love, 36 stations": (  # examples/methods/love, SWANT 4.1.0
        (0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.5),
        (0.83, 0.82, 0.63, 0.53, 0.62, 0.55, 0.50),
        (0.82, 0.84, 0.68, 0.54, 0.39, 0.33, 0.35),
    ),
    "Rayleigh, 100 stations": (  # examples/workflows/areal, SWANT 4.0.0
        (0, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5),
        (0.91, 0.87, 0.81, 0.65, 0.71, 0.74, 0.63),
        (0.84, 0.70, 0.55, 0.42, 0.45, 0.40, 0.31),
    ),
    "Rayleigh, line of 81": (  # examples/workflows/line, SWANT 4.0.0
        (0, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5),
        (0.96, 0.96, 0.92, 0.85, 0.72, 0.76, 0.67, 0.79),
        (1.00, 0.97, 0.77, 0.83, 1.12, 0.92, 0.60, 0.88),
    ),
}
# examples/methods/maps, SWANT 4.1.0: period (s), correlation with the true map, share of its amplitude
MAPS = {
    "phase velocity": ((0.5, 0.67, 1.0, 1.33, 2.0), (0.25, 0.86, 0.89, 0.84, 0.72), (0.09, 0.64, 0.73, 0.69, 0.56)),
    "group velocity": ((0.53, 0.67, 1.0, 1.33), (0.19, 0.54, 0.75, 0.73), (0.06, 0.27, 0.42, 0.49)),
}
# relative misfit (%) of the joint run of southern Tibet, from its log, SWANT 4.1.0
MISFIT = {"each wave alone": (1.14, 1.04), "one Vs": (1.27, 1.09), "Vsv, Vsh/Vsv": (1.19, 0.98)}
SHIFT = (
    5.0  # km, added to the depths of the published model: they are taken to count from sea level, ours from the ground
)


def recovery():
    fig, axs, _ = T.sheet(1, 2, 0.85, gap=0.6, bottom=0.95)
    for (name, (depth, *values)), color, mark in zip(RECOVERY.items(), T.SERIES, "osD^"):
        for ax, v in zip(axs[0], values):
            ax.plot(v, depth, mark + "-", color=color, ms=4, lw=1.4, label=name)
    for ax, letter, text in zip(axs[0], "ab", ("Correlation with the true change", "Share of its amplitude")):
        ax.axvline(1, color=T.GREY, lw=0.8)
        ax.set(xlim=(0, 1.2), ylim=(1.58, -0.05), xlabel="Recovered (1: fully)", ylabel="Depth (km)")
        T.title(ax, letter, text)
    fig.legend(*axs[0, 0].get_legend_handles_labels(), loc="lower center", ncols=2, columnspacing=3)
    T.save(fig, str(OUT / "recovery"))


def period_maps():
    fig, axs, _ = T.sheet(1, 2, 0.75, gap=0.6)
    for (name, (period, *values)), color, mark in zip(MAPS.items(), (T.INK, T.SERIES[1]), "os"):
        for ax, v in zip(axs[0], values):
            ax.plot(period, v, mark + "-", color=color, ms=4, lw=1.4, label=name)
    for ax, letter, text in zip(axs[0], "ab", ("Correlation with the true maps", "Share of their amplitude")):
        ax.set(xlim=(0.4, 2.1), ylim=(0, 1), xlabel="Period (s)", ylabel="Recovered (1: fully)")
        T.title(ax, letter, text)
    axs[0, 0].legend(loc="lower right")
    T.save(fig, str(OUT / "period_maps"))


def published(runs, folder):
    lon, lat, depth, ours = api.read_model(runs / "rayleigh" / "5_joint" / "data" / "anisotropic_model.csv")
    stations = np.genfromtxt(
        runs / "love/2_cc/data/stations_used.csv", delimiter=",", names=True, dtype=None, encoding=None
    )
    stations = np.c_[stations["longitude"], stations["latitude"]]
    points = np.stack(np.meshgrid(lon, lat, 1000 * np.maximum(depth - SHIFT, 0), indexing="ij"), axis=-1)
    theirs = {}
    for name, file in (("vs_voigt_kms", "Model_Vs"), ("anisotropy_percent", "Model_RA")):  # lon, lat, -depth (m), value
        table = np.loadtxt(folder / file)
        columns = np.round(table[:, 0], 2), np.round(table[:, 1], 2), np.round(-table[:, 2])
        axes = [np.unique(c) for c in columns]
        grid = np.empty([len(a) for a in axes])
        grid[tuple(np.searchsorted(a, c) for a, c in zip(axes, columns))] = table[:, 3]
        theirs[name] = RegularGridInterpolator(axes, grid)(points)

    # means over the nodes inside the array that rays of both waves cross
    hull = Delaunay(stations[ConvexHull(stations).vertices])
    use = hull.find_simplex(np.stack(np.meshgrid(lon, lat, indexing="ij"), axis=-1)) >= 0
    use = use[:, :, None] & (ours["dws_rayleigh"] > 0) & (ours["dws_love"] > 0)
    shown = [k for k, z in enumerate(depth[:-1]) if z >= 6]
    fig, axs, _ = T.sheet(1, 3, 1.25, gap=0.55)
    for ax, name in zip(axs[0], theirs):
        for model, color, mark, label in ((ours, T.INK, "o", "SWANT"), (theirs, T.SERIES[1], "s", "published")):
            mean = [model[name][:, :, k][use[:, :, k]].mean() for k in shown]
            print(name, label, " ".join("%.2f" % v for v in mean))
            ax.plot(mean, depth[shown], mark + "-", color=color, ms=4, lw=1.4, label=label)
        ax.set(ylim=(52, 4), ylabel="Depth (km)")
    for name in theirs:
        pairs = [(ours[name][:, :, k][use[:, :, k]], theirs[name][:, :, k][use[:, :, k]]) for k in shown]
        print(name, "correlation", " ".join("%.2f" % np.corrcoef(*p)[0, 1] for p in pairs))
    axs[0, 0].set(xlabel="Vs (km/s)", xlim=(3.2, 3.7))
    axs[0, 1].set(xlabel="Radial anisotropy (%)", xlim=(-8, 6))
    axs[0, 1].axvline(0, color=T.GREY, lw=0.8)
    axs[0, 1].legend(loc="upper left", handlelength=1.2, borderaxespad=0.2)
    T.title(axs[0, 0], "a", "Mean Vs")
    T.title(axs[0, 1], "b", "Mean anisotropy")
    ax = axs[0, 2]
    for n, ((name, values), color) in enumerate(zip(MISFIT.items(), ("0.75", T.RED, T.BLUE))):
        bars = ax.bar(np.arange(2) + 0.27 * (n - 1), values, 0.25, color=color, label=name)
        ax.bar_label(bars, fmt="%.2f", fontsize=7.5)
    ax.set(ylim=(0, 2.3), ylabel="Relative rms misfit (%)")
    ax.set_xticks((0, 1), ("Rayleigh", "Love"))
    ax.legend(loc="upper center", fontsize=8.5)
    T.title(ax, "c", "Fit of SWANT")
    T.save(fig, str(OUT / "published_profiles"))

    reach = stations.min(axis=0) - 0.2, stations.max(axis=0) + 0.2
    rows = (("vs_voigt_kms", 20), ("anisotropy_percent", 20), ("anisotropy_percent", 50))
    ratio = (reach[1][1] - reach[0][1]) / (reach[1][0] - reach[0][0]) / np.cos(np.radians(reach[0][1]))
    fig, axs, bars = T.sheet(3, 2, ratio, bars=(1,))
    for r, (name, z) in enumerate(rows):
        k = int(np.argmin(np.abs(depth - z)))
        fields = [model[name][:, :, k] for model in (ours, theirs)]
        inside = [
            f[np.ix_((lon >= reach[0][0]) & (lon <= reach[1][0]), (lat >= reach[0][1]) & (lat <= reach[1][1]))]
            for f in fields
        ]
        vs = name == "vs_voigt_kms"
        cmap, lim = (T.VELOCITY, T.velocity_range(*inside)) if vs else (T.CHANGE, (-10, 10))
        for c, (field, model) in enumerate(zip(fields, ("SWANT", "Published"))):
            ax = axs[r, c]
            im = T.map_panel(
                ax, lon, lat, field, cmap, lim, stations, (reach[0][0], reach[1][0], reach[0][1], reach[1][1])
            )
            T.degree_axes(ax, r == 2, c == 0)
            T.title(ax, "abcdef"[2 * r + c], "%s: %s, %d km" % (model, "Vs" if vs else "anisotropy", z))
        T.colorbar(im, bars[r, 0], "Vs (km/s)" if vs else "Anisotropy (%)")
    T.save(fig, str(OUT / "published_maps"), dpi=200)

    fig = T.plt.figure(figsize=(3.2, 2.4))  # the picture on the page of the comparisons, as those of gallery.py
    ax = fig.add_axes((0, 0, 1, 1))
    field = ours["anisotropy_percent"][:, :, int(np.argmin(np.abs(depth - 20)))]
    T.map_panel(ax, lon, lat, field, T.CHANGE, (-10, 10), stations, (88.5, 92, 28.6, 30.75))
    ax.set_aspect("auto")
    ax.set_axis_off()
    fig.savefig(OUT.parents[1] / "figures" / "gallery" / "tibet.png", dpi=200)


OUT.mkdir(exist_ok=True)
if len(sys.argv) == 3:
    published(*map(Path, sys.argv[1:]))
else:
    recovery()
    period_maps()
