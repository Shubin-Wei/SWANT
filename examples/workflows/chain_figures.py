"""The two parts of a synthetic example in five figures.

    python chain_figures.py ARRAY CONFIG_1 CONFIG_2 OUT         ARRAY: areal | line

CONFIG_1: part 1 after `swant disp`: the layered model (velocity changing with depth only), noise records simulated
          from point sources (make_waveforms.py), then swant clean, cc, disp;
CONFIG_2: part 2 after `swant checker`: the model with a basin, a fault zone and a buried pluton (model3d.py), whose
          correlations are computed from theory (make_ccfs.py; raw records through it would need a 3-D wavefield
          simulation), then swant disp, inv and checker.  Writes into OUT:

1_setup.png          (a) the noise sources of the first hour of part 1 and the disk they are drawn from; (b) the
                     stations on the structures of part 2
2_raw_records.png    part 1, raw vertical records: one whole day, 20 s of stations along the array, amplitude spectra
3_correlations.png   the stacked correlations against distance in two bands, parts 1 and 2, with the true group
                     arrival of the layered model
4_dispersion.png     measured against true: part 1, every pair's c and U with the true curves (the same for every
                     pair); part 2, measured against true c and U of every pair and frequency
5_inversion.png      part 2: the true and the recovered Vs perturbation and the recovered 2.5 km checkerboard (swant
                     checker) with its input cells outlined (map slices; a line array: sections along the line)
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import obspy
import yaml
from scipy.interpolate import RegularGridInterpolator
from scipy.signal import welch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import arrays  # noqa: E402
import make_waveforms as W  # noqa: E402
import model3d as D  # noqa: E402
import modes as M  # noqa: E402
import panels  # noqa: E402
import score as S  # noqa: E402
from panels import log_ticks, title  # noqa: E402

BANDS = ((0.4, 1.2), (1.5, 4.5))  # Hz: the correlation panels
CHECKER_SIZE = 2.5  # km


def load(cfg_path):
    cfg = yaml.safe_load(open(cfg_path))
    out = os.path.join(os.path.dirname(os.path.abspath(cfg_path)), cfg["output_dir"])
    d = np.genfromtxt(os.path.join(out, "3_disp", "data", "dispersion.csv"), delimiter=",", names=True, dtype=None,
                      encoding="utf-8")  # fmt: skip
    return cfg, out, d


def curves(d):
    """{(sta1, sta2): rows of d} in increasing frequency."""
    key = np.char.add(np.char.add(d["sta1"].astype(str), "|"), d["sta2"].astype(str))
    return {k: d[key == k] for k in np.unique(key)}


def fig_setup(kind, out):
    xy, names = arrays.stations(kind)
    fig, (a0, ax) = plt.subplots(1, 2, figsize=(7.4, 3.8), gridspec_kw=dict(wspace=0.32))
    src = np.vstack([W.sources(i, xy, W.SEED)[0] for i in range(int(3600 / W.CHUNK_S))])
    r3 = 3 * np.hypot(*xy.T).max()
    a0.plot(*src.T, ".", ms=1.2, color="0.55", rasterized=True)
    a0.add_patch(plt.Circle((0, 0), r3, fill=False, ls="--", lw=0.8, color="k"))
    a0.plot(*xy.T, "^", ms=2.5, mfc="C3", mec="C3")
    a0.set(xlim=(-1.08 * r3, 1.08 * r3), ylim=(-1.08 * r3, 1.08 * r3), aspect="equal", xlabel="East (km)",
           ylabel="North (km)")  # fmt: skip
    title(a0, "a", "part 1: %d noise sources of the first hour" % len(src))
    x = np.linspace(-10, 10, 401)
    X, Y = np.meshgrid(x, x)
    ax.contourf(x, x, 100 * D.anomaly(X, Y, 0.30), levels=[-35, -24, -10], colors=["#c44e52", "#f0b8b8"], alpha=0.6)
    ax.contour(x, x, 100 * D.anomaly(X, Y, 1.1), levels=[5], colors="#4c72b0", linewidths=1.0)
    ax.plot(*xy.T, "^", ms=4.5 if kind == "areal" else 3, mfc="k", mec="w", mew=0.4)
    labels = (("basin, 0–0.6 km\n(−30 %)", "k", (-6.5, -8.8), (-3.6, -4.1)),
              ("fault zone, 0–1.8 km\n(−20 %)", "k", (4.6, -8.8), (-0.8, -6.6)),
              ("buried pluton, 0.6–1.6 km\n(+15 %)", "#4c72b0", (1.8, 8.6), (-0.3, 4.4)))  # fmt: skip
    for text, color, at, point in labels:  # in the margin, off the stations
        ax.annotate(text, point, at, ha="center", va="center", fontsize=7.5, color=color,
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.6, shrinkA=1, shrinkB=0))  # fmt: skip
    ax.set(
        xlim=(-10, 10),
        ylim=(-10, 10),
        aspect="equal",
        xlabel="East (km)",
        ylabel="North (km)",
        xticks=range(-10, 11, 5),
        yticks=range(-10, 11, 5),
    )
    title(ax, "b", "part 2: %d stations on the structures" % len(names))
    fig.savefig(os.path.join(out, "1_setup.png"), bbox_inches="tight")
    plt.close(fig)


def fig_raw(kind, cfg, out):
    xy, names = arrays.stations(kind)
    if kind == "areal":  # the stations nearest the line y = -1.5 km, west to east
        near = np.argsort(np.abs(xy[:, 1] + 1.5))[:10]
        pick = near[np.argsort(xy[near, 0])][::-1][:8][::-1]
    else:
        pick = np.linspace(0, len(names) - 1, 8).astype(int)
    st = {n: obspy.read(os.path.join(cfg["data"]["raw_dir"], "%s.mseed" % n))[0] for n in np.array(names)[pick]
          if os.path.exists(os.path.join(cfg["data"]["raw_dir"], "%s.mseed" % n))}  # fmt: skip
    fig = plt.figure(figsize=(7.2, 6.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.55, 1], hspace=0.45, wspace=0.28)
    ax = fig.add_subplot(gs[0, :])
    tr = max(st.values(), key=lambda t: t.stats.npts)  # a station with the whole record
    hours = tr.stats.npts / tr.stats.sampling_rate / 3600
    t = np.arange(tr.stats.npts) / tr.stats.sampling_rate / 3600
    ax.plot(t[::5], tr.data[::5], "k", lw=0.2)
    ax.set(xlim=(0, hours), xlabel="Hour (UTC)", ylabel="Counts")
    title(ax, "a", "%s: %g h of the raw vertical record" % (tr.id, round(hours)))
    ax = fig.add_subplot(gs[1, 0])
    t0 = 3600.0
    for k, (n, tr) in enumerate(st.items()):
        fs = tr.stats.sampling_rate
        seg = tr.data[int(t0 * fs) : int((t0 + 30) * fs)].astype(float)
        ax.plot(np.arange(seg.size) / fs, k + 0.45 * seg / np.abs(seg).max(), "k", lw=0.4)
    ax.set_yticks(range(len(st)), list(st))
    ax.set(xlim=(0, 30), xlabel="Time after 01:00 (s)")
    title(ax, "b", "30 s of %d stations, %s" % (len(st), "west to east" if kind == "areal" else "south to north"))
    ax = fig.add_subplot(gs[1, 1])
    for n, tr in st.items():
        f, p = welch(tr.data[: int(3600 * tr.stats.sampling_rate)].astype(float), tr.stats.sampling_rate,
                     nperseg=2048)  # fmt: skip
        ax.loglog(f[1:], np.sqrt(p[1:]), lw=0.6, color="0.35")
    ax.axvspan(cfg["cc"]["fmin_hz"], cfg["cc"]["fmax_hz"], color="0.9", zorder=0)
    ax.set(xlim=(0.05, 10), xlabel="Frequency (Hz)", ylabel=r"Amplitude (counts/$\sqrt{\rm Hz}$)")
    title(ax, "c", "spectra; grey: correlation band")
    fig.savefig(os.path.join(out, "2_raw_records.png"), bbox_inches="tight")
    plt.close(fig)


def fig_ccf(out_1, out_2, out, kind):
    f0, c0, u0, _ = M.read_table(os.path.join(M.HERE, "modes_layered.csv"))[0]
    width = 0.15 if kind == "areal" else 0.2
    fig, axs = plt.subplots(2, 2, figsize=(7.6, 6.8), gridspec_kw=dict(hspace=0.38, wspace=0.22))
    im = None
    for i, band in enumerate(BANDS):
        ax = axs[0, i]
        lags, r, emp, _, _ = S.ccf_bins(out_1, band, width, max_r=None)
        maxdist = float(r.max() + width / 2)
        tmax = min(lags[-1], 1.15 * maxdist / np.interp(band[0], f0, u0))
        img = np.clip(emp / np.percentile(np.abs(emp[emp != 0]), 98), -1, 1)
        half = (r[1] - r[0]) / 2
        im = ax.imshow(
            img,
            extent=[lags[0], lags[-1], r[-1] + half, r[0] - half],
            aspect="auto",
            cmap="bwr",
            vmin=-1,
            vmax=1,
            interpolation="bilinear",
            rasterized=True,
        )
        for fq, ls in ((band[0], "--"), (band[1], ":")):
            u = np.interp(fq, f0, u0)
            rr = np.array([0, maxdist])
            ax.plot(rr / u, rr, "k", ls=ls, lw=0.9, label="arrival at %g Hz" % fq)
            ax.plot(-rr / u, rr, "k", ls=ls, lw=0.9)
        ax.set(xlim=(-tmax, tmax), ylim=(0, maxdist), xlabel="Lag (s)")
        ax.xaxis.set_major_locator(plt.MaxNLocator(5, symmetric=True))
        if i == 0:
            ax.set_ylabel("Distance (km)")
        ax.legend(fontsize=7, loc="lower right", framealpha=0.85)
        title(ax, "ab"[i], "swant cc, %g–%g Hz" % band)
    cb = fig.colorbar(im, ax=axs[0, :], fraction=0.022, pad=0.02, ticks=[-1, 0, 1])
    cb.set_label("Normalised amplitude")

    targets = (
        ([3.0, 6.0, 9.0, 12.0, 15.0] if kind == "areal" else [2.0, 5.0, 8.0, 11.0, 14.0]),
        [1.5, 3.0, 4.5, 6.0, 7.5],
    )
    for i, (band, r_lim, tlist) in enumerate(zip(BANDS, (None, 8.0), targets)):
        ax = axs[1, i]
        lags, r, emp, th, corr = S.ccf_bins(out_1, band, width, max_r=r_lim)
        tmax = min(lags[-1], 1.15 * max(tlist) / np.interp(band[0], f0, u0) + 1.5 / band[0])
        win = np.abs(lags) <= tmax
        yticks, ylabs = [], []
        for k, rt in enumerate(tlist):
            idx = int(np.argmin(np.abs(r - rt)))
            ax.plot(lags[win], k + 0.42 * emp[idx, win], "k", lw=0.85, label="swant cc" if k == 0 else None)
            ax.plot(lags[win], k + 0.42 * th[idx, win], "C3--", lw=0.85, label="theory" if k == 0 else None)
            ax.text(
                tmax * 0.97,
                k + 0.24,
                "r %.2f" % corr[idx],
                ha="right",
                va="bottom",
                fontsize=7,
                color="0.25",
                bbox=dict(boxstyle="round,pad=0.08", fc="w", ec="none", alpha=0.8),
            )
            yticks.append(k)
            ylabs.append("%.2f" % r[idx])
        ax.set(xlim=(-tmax, tmax), ylim=(-0.55, len(tlist) - 0.15), xlabel="Lag (s)")
        ax.set_yticks(yticks, ylabs)
        if i == 0:
            ax.set_ylabel("Distance (km)")
            ax.legend(fontsize=7, loc="upper left", frameon=False, ncol=2)
        note = "to %g km, " % r_lim if r_lim is not None else ""
        title(ax, "cd"[i], "%g–%g Hz (%smedian r %.2f)" % (*band, note, float(np.median(corr))))
    fig.savefig(os.path.join(out, "3_correlations.png"), bbox_inches="tight", dpi=200)
    plt.close(fig)


def fig_dispersion(d1, d2, cfg_2, out):
    """Measured against true: part 1 the curves of every pair over the true fundamental mode, part 2 every value
    against its true value (the accuracy numbers: score.py, methods section 9)."""
    f0, c0, u0, _ = M.read_table(os.path.join(M.HERE, "modes_layered.csv"))[0]
    fig, axs = plt.subplots(2, 2, figsize=(7.4, 7.0), gridspec_kw=dict(hspace=0.38, wspace=0.3))
    cv = curves(d1)
    for k, (col, name, true) in enumerate((("c_kms", "c", c0), ("u_kms", "U", u0))):
        ax = axs[0, k]
        n = 0
        for rows in cv.values():
            ok = np.isfinite(rows[col])
            if ok.any():
                n += 1
                ax.plot(rows["frequency_hz"][ok], rows[col][ok], color="0.45", lw=0.3, alpha=0.14)
        ax.plot(f0, true, "C3", lw=1.4, label="true (fundamental mode)")
        ax.plot([], [], color="0.45", lw=0.8, label="measured, each pair")
        f = d1["frequency_hz"]
        log_ticks(ax, f.min(), f.max())
        ax.set(xlim=(f.min() / 1.1, f.max() * 1.1), ylim=(0.6, 3.2), xlabel="Frequency (Hz)",
               ylabel="%s (km/s)" % name)  # fmt: skip
        ax.legend(fontsize=7, frameon=False, loc="upper right")
        title(ax, "ab"[k], "part 1, %s: %d pairs" % (name, n))
    tr = truth_3d(cfg_2)
    c_t, u_t = np.full(len(d2), np.nan), np.full(len(d2), np.nan)
    key = np.char.add(np.char.add(d2["sta1"].astype(str), "|"), d2["sta2"].astype(str))
    for k, rows in tr.items():
        i = key == k
        lf = np.log(d2["frequency_hz"][i])
        c_t[i] = np.interp(lf, np.log(rows["frequency_hz"]), rows["c_kms"])
        u_t[i] = np.interp(lf, np.log(rows["frequency_hz"]), rows["u_kms"])
    for k, (col, true, name) in enumerate((("c_kms", c_t, "c"), ("u_kms", u_t, "U"))):
        ax = axs[1, k]
        ok = np.isfinite(d2[col]) & np.isfinite(true)
        ax.hist2d(true[ok], d2[col][ok], bins=120, range=((0.6, 3.4), (0.6, 3.4)), cmap="Greys", cmin=1, norm="log")
        ax.plot([0.6, 3.4], [0.6, 3.4], "C3", lw=0.8)
        ax.set(aspect="equal", xlabel="True %s (km/s)" % name, ylabel="Measured %s (km/s)" % name)
        title(ax, "cd"[k], "part 2, %s: every pair and frequency" % name)
    fig.savefig(os.path.join(out, "4_dispersion.png"), bbox_inches="tight")
    plt.close(fig)


def truth_3d(cfg_path):
    t = np.genfromtxt(os.path.join(os.path.dirname(os.path.abspath(cfg_path)), "pairs_true.csv"), delimiter=",",
                      names=True, dtype=None, encoding="utf-8")  # fmt: skip
    return curves(t)


def model_grid(path, column):
    """A model table of SWANT (lon, lat, depth, values) -> x, y (km from the array centre), depths and the column
    [x, y, depth]."""
    a = np.loadtxt(path, delimiter=",", skiprows=1)
    lon, lat, depth = (np.unique(np.round(a[:, k], 6)) for k in range(3))
    v = np.full((len(lon), len(lat), len(depth)), np.nan)
    v[tuple(np.searchsorted(u, np.round(a[:, k], 6)) for k, u in enumerate((lon, lat, depth)))] = a[:, column]
    return *panels.grid_km(lon, lat), depth, v


def fig_inversion(kind, out_2, out):
    """Part 2: the true and the recovered dVs (% of the velocity outside the structures at the same depth) and the
    recovered checkerboard (swant checker), whose input cells are outlined."""
    model = os.path.join(out_2, "4_inv", "data", "vs_model.csv")
    x, y, dep, V = model_grid(model, 3)
    V, dep = panels.percent(V, x, y, dep, model_grid(model, 5)[3] > 0), dep[:-1]
    ck = os.path.join(out_2, "5_checker_%gkm" % CHECKER_SIZE, "data")
    _, _, dep_c, put = model_grid(os.path.join(ck, "model.csv"), 3)
    _, _, _, got = model_grid(os.path.join(ck, "model.csv"), 4)
    numbers = {round(z, 4): v for z, _, *v in S.inversion(out_2, kind == "line")}
    numbers_c = {round(z, 4): v for z, _, *v in np.loadtxt(os.path.join(ck, "recovery.csv"), delimiter=",", skiprows=1)}
    draw = slices if kind == "areal" else sections
    draw(x, y, dep, V, dep_c, put, got, numbers, numbers_c).savefig(os.path.join(out, "5_inversion.png"))


def slices(x, y, dep, V, dep_c, put, got, numbers, numbers_c):
    fig = plt.figure(figsize=(7.5, 6.5))
    gs = fig.add_gridspec(3, 6, width_ratios=[1, 1, 0.05, 0.3, 1, 0.05], wspace=0.12, hspace=0.3,
                          left=0.075, right=0.93, top=0.965, bottom=0.065)  # fmt: skip
    stations = arrays.stations("areal")[0]
    fine = np.linspace(-8, 8, 321)
    for r, (z, lim) in enumerate(((0.3, 30), (1.0, 20), (1.5, 20))):
        k, kc = (int(np.argmin(np.abs(d - z))) for d in (dep, dep_c))
        true = 100 * D.anomaly(*np.meshgrid(fine, fine, indexing="ij"), dep[k])
        drawn = ((0, fine, fine, true, lim, "true, %g km" % z, None),
                   (1, x, y, V[:, :, k], lim, "SWANT", numbers[round(dep[k], 4)]),
                   (4, x, y, got[:, :, kc], 10, "checkerboard", numbers_c[round(dep_c[kc], 4)]))  # fmt: skip
        for n, (c, p, q, v, vl, name, rs) in enumerate(drawn):
            ax = fig.add_subplot(gs[r, c])
            im = panels.slice_map(ax, p, q, v, vl, stations)
            title(ax, "abcdefghi"[3 * r + n], name + (", r %.2f, slope %.2f" % tuple(rs) if rs else ""))
            if c == 1:
                ax.contour(fine, fine, true.T, levels=[-5, 5], colors="0.25", linestyles="--", linewidths=0.7)
            if c == 4:
                ax.contour(x, y, put[:, :, kc].T, levels=[0], colors="0.35", linewidths=0.6)
            ax.tick_params(labelbottom=r == 2, labelleft=c != 1)
            ax.set(xlabel="East (km)" if r == 2 else "", ylabel="North (km)" if c == 0 else "")
            if c:
                fig.colorbar(im, cax=fig.add_subplot(gs[r, c + 1]), extend="both").set_label("dVs (%)", labelpad=1)
    return fig


def sections(x, y, dep, V, dep_c, put, got, numbers, numbers_c):
    """Along the line, linear between the nodes."""
    fig = plt.figure(figsize=(7.5, 6.6))
    gs = fig.add_gridspec(3, 2, width_ratios=[1, 0.018], wspace=0.05, hspace=0.36,
                          left=0.08, right=0.91, top=0.955, bottom=0.08)  # fmt: skip
    zmax = float(dep_c[-1])
    sta = (arrays.stations("line")[0] - arrays.LINE_CENTRE) @ arrays.LINE_ALONG
    s, z = np.linspace(sta.min(), sta.max(), 641), np.linspace(0, zmax, 301)  # km along the line, depth
    at = arrays.on_line(np.repeat(s, z.size))
    zz = np.tile(z, s.size)

    def along(values, depths):
        return RegularGridInterpolator((x, y, depths), values)(np.c_[at, zz]).reshape(s.size, z.size).T

    true = 100 * D.anomaly(*at.T, zz).reshape(s.size, z.size).T
    rows = ((true, "true", 30, None), (along(V, dep), "SWANT", 30, numbers),
            (along(got, dep_c), "checkerboard", 10, numbers_c))  # fmt: skip
    for r, (v, name, lim, rs) in enumerate(rows):
        ax = fig.add_subplot(gs[r, 0])
        im = ax.pcolormesh(s, z, v, cmap=panels.PERTURBATION, vmin=-lim, vmax=lim, shading="gouraud", rasterized=True)
        ax.plot(sta, np.zeros(len(sta)), "^", ms=3, mfc="k", mec="w", mew=0.3, clip_on=False)
        ax.set(
            ylim=(zmax, 0),
            ylabel="Depth (km)",
            xlabel="Distance from the centre, south to north (km)" if r == 2 else "",
        )
        ax.tick_params(labelbottom=r == 2)
        title(ax, "abc"[r], name)
        if r == 1:
            ax.contour(s, z, true, levels=[-5, 5], colors="0.25", linestyles="--", linewidths=0.7)
        if r == 2:
            ax.contour(s, z, along(put, dep_c), levels=[0], colors="0.35", linewidths=0.6)
        if rs:
            v = np.array([q for q in rs.values() if np.isfinite(q[0])])
            text = "r %.2f–%.2f, slope %.2f–%.2f" % (*np.sort(v[:, 0])[[0, -1]], *np.sort(v[:, 1])[[0, -1]])
            ax.set_title(text, loc="right", fontsize=9)
        else:
            exaggeration = ax.bbox.height / zmax / (ax.bbox.width / np.ptp(s))
            ax.set_title("vertical exaggeration %.1f" % exaggeration, loc="right", fontsize=9)
        fig.colorbar(im, cax=fig.add_subplot(gs[r, 1]), extend="both").set_label("dVs (%)")
    return fig


def main():
    kind, c1, c2, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    cfg1, out1, d1 = load(c1)
    _, out2, d2 = load(c2)
    fig_setup(kind, out)
    fig_raw(kind, cfg1, out)
    fig_ccf(out1, out2, out, kind)
    fig_dispersion(d1, d2, c2, out)
    fig_inversion(kind, out2, out)


if __name__ == "__main__":
    main()
