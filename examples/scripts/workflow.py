"""The workflow figure: what each step of SWANT does to the data of the areal example.

    python workflow.py AREAL JOINT OUT [--chinese]

AREAL: the work folder of examples/areal, after `swant lcurve` and `swant resolution` of its part 2 too; JOINT: the work
folder of examples/joint.  Columns: the four main steps, one station pair above, all pairs below; bottom row: the steps
that can follow the inversion.
"""

import argparse
import os

import arrays
import chain_figures as F
import h5py
import matplotlib.pyplot as plt
import modes
import numpy as np
import obspy
import panels
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from scipy.signal import butter, sosfiltfilt

from swant import api, ftan, signal
from swant.plotting.style import ENERGY

BAND = 0.4, 1.2  # Hz, of the correlations drawn
BLUE, GREY = ("#dbe7f3", "#2c5f8a"), ("#ececec", "#666666")  # fill and edge of the boxes: main steps, optional steps
CHINESE = {
    "one\nstation pair": "一个台对",
    "all pairs": "所有台对",
    "optional": "可选",
    "records to clean days": "原始记录 → 干净的整天数据",
    "days to stacked correlations": "整天数据 → 叠加的互相关",
    "correlations to group and phase velocities": "互相关 → 群速度和相速度",
    "travel times to 3-D Vs": "走时 → 三维 Vs 模型",
    "which weight?": "平滑取多大？",
    "what size can be seen?": "多大的异常看得见？",
    "what does a value average?": "每个值是哪一片的平均？",
    "with Love waves: Vsv and Vsh/Vsv": "加上 Love 波：Vsv 和 Vsh/Vsv",
    "records of A and B": "A、B 两台的记录",
    "stations": "台站",
    "correlation of A and B": "A–B 的互相关",
    "correlations by distance": "按距离排列的互相关",
    "time–frequency map": "时频图",
    "velocities of A–B": "A–B 的频散",
    "array reference": "台阵参考曲线",
    "c of every pair": "每个台对的 c",
    "Vs from south to north": "南北向 Vs 剖面",
    "Vs at %g km": "%g km 深的 Vs",
    "L-curve": "L 曲线",
    "c (km/s)": "c (km/s)",
    "weight %g": "权重 %g",
    "checkerboard, %g km": "棋盘，%g km 深",
    "kernel of a node": "一个节点的平均核",
    "Vsv, %g km": "Vsv，%g km 深",
    "Vsh/Vsv − 1, %g km": "Vsh/Vsv − 1，%g km 深",
    "Time (s)": "时间 (s)",
    "East (km)": "东 (km)",
    "North (km)": "北 (km)",
    "Lag (s)": "时延 (s)",
    "Distance (km)": "台间距 (km)",
    "Frequency (Hz)": "频率 (Hz)",
    "Velocity (km/s)": "速度 (km/s)",
    "U (km/s)": "U (km/s)",
    "Depth (km)": "深度 (km)",
    "Residual (%)": "走时残差 (%)",
    "Roughness (%)": "模型粗糙度 (%)",
    "stack": "叠加",
    "true": "真值",
}


def pair_to_follow(names, distance, table):
    """The pair with the most accepted velocities among those about 8 km apart."""
    count = np.array([np.isfinite(rows["c_kms"]).sum() + np.isfinite(rows["u_kms"]).sum()
                      if (rows := table.get(name)) is not None else 0 for name in names])  # fmt: skip
    return int(np.argmax(np.where(np.abs(distance - 8) < 1, count, -1)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("areal", "joint", "out"):
        parser.add_argument(name)
    parser.add_argument("--chinese", action="store_true")
    a = parser.parse_args()
    t = (lambda text: CHINESE[text]) if a.chinese else (lambda text: text)
    if a.chinese:
        plt.rcParams["font.family"] = ["STIXGeneral", "Noto Serif CJK SC"]

    cfg, one, d1 = F.load(os.path.join(a.areal, "part1", "config.yaml"))
    two = F.load(os.path.join(a.areal, "part2", "config.yaml"))[1]
    xy, station_names = arrays.stations("areal")
    fig = plt.figure(figsize=(13.4, 8.6))
    left, width, gap = 0.08, 0.126, 0.0635  # of the five columns; the third step has two
    column = [left + k * (width + gap) for k in range(5)]
    bottom = 0.7, 0.422, 0.06
    height = width * 13.4 / 8.6
    grid = [[fig.add_axes([x, y, width, height]) for x in column] for y in bottom]

    def label(ax, text, xlabel, ylabel):
        ax.set_title(text, fontsize=11, loc="left", pad=4)
        ax.set_xlabel(t(xlabel), labelpad=1)
        ax.set_ylabel(t(ylabel) if ylabel else "", labelpad=4)

    def box(first, last, y, command, text, colors):
        x0, x1 = column[first] - 0.045, column[last] + width + 0.01
        fig.add_artist(FancyBboxPatch((x0, y), x1 - x0, 0.053, boxstyle="round,pad=0,rounding_size=0.006", fc=colors[0], ec=colors[1], lw=1,
                                      transform=fig.transFigure))  # fmt: skip
        fig.text(
            (x0 + x1) / 2, y + 0.037, command, ha="center", va="center", fontsize=13, weight="bold", color=colors[1]
        )
        fig.text((x0 + x1) / 2, y + 0.014, t(text), ha="center", va="center", fontsize=10.5)

    main_steps = ((0, 0, "swant clean", "records to clean days"), (1, 1, "swant cc", "days to stacked correlations"),
                  (2, 3, "swant disp", "correlations to group and phase velocities"),
                  (4, 4, "swant inv", "travel times to 3-D Vs"))  # fmt: skip
    for first, last, command, text in main_steps:
        box(first, last, 0.94, command, text, BLUE)
        if last < 4:
            x = column[last] + width + 0.01
            fig.add_artist(FancyArrowPatch((x - 0.001, 0.9665), (x + 0.0095, 0.9665), transform=fig.transFigure,
                                           arrowstyle="-|>", mutation_scale=14, color=BLUE[1], lw=2))  # fmt: skip
    for first, last, command, text in ((0, 0, "swant lcurve", "which weight?"),
                                       (1, 1, "swant checker", "what size can be seen?"),
                                       (2, 2, "swant resolution", "what does a value average?"),
                                       (3, 4, "swant joint", "with Love waves: Vsv and Vsh/Vsv")):  # fmt: skip
        box(first, last, 0.293, command, text, GREY)
    for row, text in enumerate(("one\nstation pair", "all pairs", "optional")):
        fig.text(0.012, bottom[row] + height / 2, t(text), rotation=90, ha="center", va="center", fontsize=12,
                 color="0.35", linespacing=1.1)  # fmt: skip

    with h5py.File(os.path.join(one, "2_cc", "data", "stack.h5"), "r") as h:
        fs, distances, stack_all = float(h.attrs["fs"]), h["dist_km"][:], h["ccf"][:].astype(float)
        sta1, sta2, days = h["sta1"][:].astype(str), h["sta2"][:].astype(str), h["days"][:].astype(str)
    table = F.curves(d1)
    k = pair_to_follow(np.char.add(np.char.add(sta1, "|"), sta2), distances, table)
    pair, distance, stack = (sta1[k], sta2[k]), distances[k], stack_all[k]
    measured = table["|".join(pair)]
    f0, c0, u0, _ = modes.read_table(os.path.join(modes.HERE, "modes_layered.csv"))[0]
    lags = (np.arange(stack.size) - stack.size // 2) / fs
    band = butter(4, BAND, "bandpass", fs=fs, output="sos")
    code = [name.split(".")[-1] for name in pair]

    # swant clean: 20 s of the raw records of the pair; the stations
    ax = grid[0][0]
    for i, name in enumerate(code):
        tr = obspy.read(os.path.join(cfg["data"]["raw_dir"], "%s.mseed" % name))[0]
        rate = tr.stats.sampling_rate
        x = tr.data[int(3600 * rate) : int(3620 * rate)].astype(float)
        ax.plot(np.arange(x.size) / rate, 1 - i + 0.42 * x / np.abs(x).max(), "k", lw=0.5)
    ax.set(xlim=(0, 20), ylim=(-0.55, 1.55), yticks=(1, 0), yticklabels=("A", "B"))
    label(ax, t("records of A and B"), "Time (s)", "")
    ax = grid[1][0]
    ax.plot(*xy.T, "^", ms=3.5, mfc="0.6", mec="0.3", mew=0.4)
    ends = xy[[station_names.index(name) for name in code]]
    ax.plot(*ends.T, "C3^-", ms=6, lw=1)
    for name, p, q in zip("AB", ends, ends[::-1]):  # on the side away from the other station
        ax.annotate(
            name, p, (5 if p[0] > q[0] else -13, -3), textcoords="offset points", color="C3", weight="bold", fontsize=11
        )
    ax.set(aspect="equal", xlim=(-8.2, 8.2), ylim=(-8.2, 8.2), xticks=(-5, 0, 5), yticks=(-5, 0, 5))
    label(ax, t("stations"), "East (km)", "North (km)")

    # swant cc: the parts of the pair's correlation and their stack; the mean correlation of each distance
    parts = []
    for day in days:
        with h5py.File(os.path.join(one, "2_cc", "data", "days", day), "r") as h:
            parts.extend(h["ccf"][:, k].astype(float))
    ax = grid[0][1]
    shown = sosfiltfilt(band, np.vstack([*parts, stack]), axis=1)
    offset = np.r_[np.arange(len(parts)), len(parts) + 0.6]
    for i, x in enumerate(shown):
        last = i == len(parts)
        ax.plot(lags, offset[i] + (0.7 if last else 0.42) * x / np.abs(x).max(), color="k" if last else "0.55", lw=0.7)
    hours = cfg["cc"]["substack_hours"]
    ax.set(xlim=(-15, 15), ylim=(-0.7, offset[-1] + 0.9), yticks=(0, len(parts) - 1, offset[-1]))
    ax.set_yticklabels(["%g h" % hours, "%g h" % (len(parts) * hours), t("stack")], rotation=90, va="center")
    label(ax, t("correlation of A and B"), "Lag (s)", "")
    ax = grid[1][1]
    x = sosfiltfilt(band, stack_all, axis=1)
    x /= np.abs(x).max(axis=1, keepdims=True)
    bins = np.floor(distances / 0.3).astype(int)
    keep = np.unique(bins)
    image = np.array([x[bins == b].mean(axis=0) for b in keep])
    ax.pcolormesh(
        lags, 0.3 * keep + 0.15, image, cmap="RdBu_r", vmin=-0.8, vmax=0.8, shading="gouraud", rasterized=True
    )
    ax.set(xlim=(-20, 20), ylim=(1, 16))
    label(ax, t("correlations by distance"), "Lag (s)", "Distance (km)")

    # swant disp: envelopes behind Gaussian filters and the pair's velocities; the F-J spectrum and every pair's c
    ax = grid[0][2]
    mid = stack.size // 2
    f = np.geomspace(0.3, 6, 80)
    alpha = ftan.alpha_for_freqs(distance, f, np.interp(f, f0, c0))
    envelope = np.abs(signal.analytic_bank(0.5 * (stack[mid:] + stack[mid::-1])[None], fs, f, alpha)[0])
    v = np.linspace(0.6, 3.3, 200)
    image = np.array([np.interp(distance / v, np.arange(e.size) / fs, e / e.max()) for e in envelope])
    ax.pcolormesh(f, v, image.T, cmap=ENERGY, shading="gouraud", rasterized=True)
    ax.plot(measured["frequency_hz"], measured["u_kms"], "ko", ms=2.5)
    panels.log_ticks(ax, 0.3, 6)
    label(ax, t("time–frequency map"), "Frequency (Hz)", "U (km/s)")
    ax = grid[0][3]
    for name, true, marker, color in (("c", c0, "o", "C0"), ("U", u0, "s", "C1")):
        ax.errorbar(measured["frequency_hz"], measured["%s_kms" % name.lower()], fmt=marker, ms=3, color=color, elinewidth=0.8,
                    yerr=measured["sigma_kms" if name == "c" else "u_sigma_kms"], label=name)  # fmt: skip
        ax.plot(f0, true, "k", lw=0.8, zorder=0, label=t("true") if name == "U" else None)
    panels.log_ticks(ax, 0.3, 6)
    ax.set(xlim=(0.3, 6), ylim=(0.6, 3.3))
    ax.legend(frameon=False, fontsize=10.5, handlelength=1.2)
    label(ax, t("velocities of A–B"), "Frequency (Hz)", "Velocity (km/s)")
    ax = grid[1][2]
    with h5py.File(os.path.join(one, "3_disp", "data", "fj.h5"), "r") as h:
        fj_f, fj_c, image, picks = h["freqs"][:], h["c"][:], h["image"][:], h["picks"][:]
    ax.pcolormesh(fj_f, fj_c, (image / np.nanmax(image, axis=1, keepdims=True)).T, cmap=ENERGY, vmin=0,
                  shading="gouraud", rasterized=True)  # fmt: skip
    ax.plot(fj_f, picks, "ko", ms=2.5)
    panels.log_ticks(ax, 0.3, 6)
    ax.set(xlim=(0.3, 6), ylim=(0.8, 3.3))
    label(ax, t("array reference"), "Frequency (Hz)", "c (km/s)")
    ax = grid[1][3]
    for rows in table.values():
        ax.plot(rows["frequency_hz"], rows["c_kms"], color="0.3", lw=0.3, alpha=0.12, rasterized=True)
    panels.log_ticks(ax, 0.3, 6)
    ax.set(xlim=(0.3, 6), ylim=(0.8, 3.3))
    label(ax, t("c of every pair"), "Frequency (Hz)", "c (km/s)")

    # swant inv: the model along the section through the basin and the pluton, and at 1 km
    def colorbar(ax, im, text, ticks):
        bar = fig.colorbar(im, cax=ax.inset_axes([1.03, 0, 0.045, 1]), ticks=ticks)
        bar.ax.set_title(text, fontsize=9.5, pad=4, loc="center")

    model = os.path.join(two, "4_inv", "data", "vs_model.csv")
    x, y, depth, vs = F.model_grid(model, 3)
    vs = panels.percent(vs, x, y, depth, F.model_grid(model, 5)[3] > 0)
    ax = grid[0][4]
    im = ax.pcolormesh(y, depth[:-1], vs[np.argmin(np.abs(x + 2))].T, cmap=panels.PERTURBATION, vmin=-20, vmax=20,
                       shading="gouraud", rasterized=True)  # fmt: skip
    ax.set(xlim=(-7, 7), ylim=(2, 0), xticks=(-5, 0, 5))
    label(ax, t("Vs from south to north"), "North (km)", "Depth (km)")
    colorbar(ax, im, "dVs (%)", (-20, 0, 20))

    def slice_at(ax, x, y, values, limit, stations, text, ticks, bar):
        im = panels.slice_map(ax, x, y, values, limit, stations)
        for marks in ax.lines:
            marks.set(ms=2, mew=0.35)
        label(ax, text, "East (km)", "North (km)")
        colorbar(ax, im, bar, ticks)

    i = int(np.argmin(np.abs(depth - 1)))
    slice_at(grid[1][4], x, y, vs[:, :, i], 20, xy, t("Vs at %g km") % depth[i], (-20, 0, 20), "dVs (%)")

    # after the inversion: L-curve, checkerboard, averaging kernel, joint inversion
    ax = grid[2][0]
    curve = np.genfromtxt(os.path.join(two, "5_lcurve", "data", "lcurve.csv"), delimiter=",", names=True)
    residual, roughness = (100 * curve["rms_relative_%s" % name] for name in ("residual", "roughness"))
    ax.plot(residual, roughness, "ko-", ms=4, lw=1)
    weight = F.load(os.path.join(a.areal, "part2", "config.yaml"))[0]["inv"]["weight"]
    used = curve["weight"] == weight
    ax.plot(residual[used], roughness[used], "C3o", ms=9, mfc="none", mew=1.8)
    ax.text(0.95, 0.9, t("weight %g") % weight, transform=ax.transAxes, ha="right", color="C3", fontsize=11)
    ax.set(xscale="log", yscale="log")
    for axis, values in ((ax.xaxis, residual), (ax.yaxis, roughness)):
        ticks = [v for v in (0.2, 0.5, 1, 1.5, 2, 3, 5, 10) if 0.95 * values.min() <= v <= 1.05 * values.max()]
        axis.set_ticks(ticks, ["%g" % v for v in ticks])
        axis.set_ticks([], minor=True)
    label(ax, t("L-curve"), "Residual (%)", "Roughness (%)")
    ax = grid[2][1]
    x, y, depth_c, found = F.model_grid(os.path.join(two, "5_checker_%gkm" % F.CHECKER_SIZE, "data", "model.csv"), 4)
    i = int(np.argmin(np.abs(depth_c - 1)))
    slice_at(ax, x, y, found[:, :, i], 10, xy, t("checkerboard, %g km") % depth_c[i], (-10, 0, 10), "dVs (%)")
    ax = grid[2][2]
    with h5py.File(os.path.join(two, "5_resolution", "data", "centre_kernels.h5"), "r") as h:
        kernels, z, node = h["kernels"][:], h["depth_km"][:], h["node_lon_lat"][:]
        x, y = panels.grid_km(h["lon"][:], h["lat"][:])
    x0, y0 = (float(q[0]) for q in panels.grid_km(node[:1], node[1:]))
    i = int(np.argmin(np.abs(z - 1)))
    kernel = kernels[i][:, :, np.argmin(np.abs(y - y0))]
    im = ax.pcolormesh(x, z, kernel / np.abs(kernel).max(), cmap="PuOr_r", vmin=-1, vmax=1, shading="gouraud",
                       rasterized=True)  # fmt: skip
    ax.plot(x0, z[i], "k+", ms=10, mew=1.5)
    ax.set(xlim=(x0 - 3, x0 + 3), ylim=(z[-1], 0))
    label(ax, t("kernel of a node"), "East (km)", "Depth (km)")
    colorbar(ax, im, "", (-1, 0, 1))
    both = api.load_config(os.path.join(a.joint, "rayleigh.yaml"))
    lon, lat, depth, values = api.read_model(both, joint=True)
    x, y = panels.grid_km(lon, lat)
    i = int(np.argmin(np.abs(depth - 0.5)))
    stations = arrays.stations("quick")[0]
    vsv = panels.percent(values["vsv_kms"], x, y, depth, values["dws_rayleigh"] > 0)[:, :, i]
    slice_at(grid[2][3], x, y, vsv, 20, stations, t("Vsv, %g km") % depth[i], (-20, 0, 20), "dVsv (%)")
    ratio = 100 * (values["vsh_vsv"][:, :, i] - 1)
    slice_at(grid[2][4], x, y, ratio, 15, stations, t("Vsh/Vsv − 1, %g km") % depth[i], (-15, 0, 15), "(%)")
    fig.savefig(a.out, dpi=200)


if __name__ == "__main__":
    main()
