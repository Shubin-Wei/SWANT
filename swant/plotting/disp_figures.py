"""Figures of step 3 (3_disp/figures):

fj_reference.png      the array's F-J spectrum, each frequency divided by its largest value, with the reference curve
                      (thin black line): the check that the reference follows the fundamental mode.  Blue, dashed: the
                      longest wavelength measured, that of which the longest path holds disp.min_wavelengths, as in
                      Cheng et al. (2021, fig. 6)
fj_reference_local.png  local phase-velocity reference along a line and the spectra at six nodes, with the local
                      and whole-array references and spatial alias onset
fj_local_maps.png     references from moving circular subarrays, at several frequencies (areal arrays when enabled)
dispersion.png        every accepted phase and group velocity curve (grey; CURVES of them at most, evenly over the
                      distances), the reference (red) and the median of all of them with their standard deviation, the
                      spread between the pairs (black)
pair_<pair>.png       three pairs (short, middle, long path): the correlation measured (symmetric component, or the
                      stronger branch with disp.branch: stronger) with the window between the fastest and slowest
                      velocity; below, as EGFAnalysisTimeFreq shows them, the group image on the left (squared envelope
                      of the measurement filters at t = dist / U) and the phase-velocity image on the right (real part of
                      a band-pass as wide as the median step of the measurement frequencies, at t = dist / c and shifted
                      by the far-field pi/4: its crests are the 2 pi branches), each with the accepted (black) and
                      rejected (grey) values and the reference (dashed)
Against frequency, or period when most of the band is below 1 Hz (style.by_period).
"""

import h5py
import numpy as np
from scipy.signal import butter, resample, sosfiltfilt

from .. import disp_pairs, ftan
from .. import dispersion as D
from ..periods import told
from ..signal import analytic_bank, branches, grid_step, sample_at_times
from ..step import data_dir
from . import colours, maps, style
from . import gmt as G
from .axes import Panel, band_axis, legend, line, rows, segments, symbol

CURVES = 2000  # curves drawn at most: more only make the grey denser and the file larger
FEW = 5  # pairs: no median from fewer


def read(step):
    """The files of swant disp -> (ref: freqs, c, u, fj_c, fj_image and, with a reference for every pair, pair_c, pair_u;
    m: the arrays of measurements.h5)."""
    table = np.genfromtxt(step.path("reference.csv"), delimiter=",", skip_header=1, names=True)
    ref = dict(c=table["c_ref_kms"], u=table["u_ref_kms"])
    with h5py.File(step.path("fj.h5"), "r") as h:
        ref.update(freqs=h["freqs"][:], fj_c=h["c"][:], fj_image=h["image"][:])
        ref["fj_correlations"] = h.attrs.get("fj_correlations")
        if "local" in h:
            ref["local"] = {key: values[()] for key, values in h["local"].items()}
    with h5py.File(step.path("measurements.h5"), "r") as h:
        m = {k: h[k][()] for k in h}
    if m["c_ref"].ndim == 2:
        ref.update(pair_c=m["c_ref"], pair_u=m["u_ref"])
    return ref, m


def make(cfg, step):
    imported = cfg.get("dispersion", {}).get("file")
    if imported:
        with step.figure("dispersion"):
            imported_curves(cfg, step)
        if not cfg["dispersion"]["merge"]:
            return
    ref, m = read(step)
    freqs, dist, sta1, sta2 = m["freqs"], m["dist_km"], m["sta1"].astype(str), m["sta2"].astype(str)
    ok, ok_u = D.accepted(m["reason"], m["c"]), D.accepted(m["reason_u"], m["u"])
    with_data = ~(m["reason"] == D.REASONS["no_data"]).all(axis=1)
    with step.figure("fj_reference"):
        longest = dist[with_data].max() / float(cfg["disp"]["min_wavelengths"])
        fj_reference(cfg, ref, longest, step.fig("fj_reference"), step.say)
    if "position_km" in ref.get("local", {}):
        with step.figure("fj_reference_local"):
            local_line(cfg, ref, step.fig("fj_reference_local"), step.say)
    elif "local" in ref:
        with step.figure("fj_local_maps"):
            local_maps(cfg, ref, step.fig("fj_local_maps"), step.say)
    if not imported:
        with step.figure("dispersion"):
            near = np.argsort(dist, kind="stable")
            curves(cfg, freqs, [(m[v][near], good[near], ref[v]) for v, good in (("u", ok_u), ("c", ok))],
               step.fig("dispersion"), step.say)  # fmt: skip
    n_ok = ok.sum(axis=1)
    have = np.where(n_ok >= 3)[0]
    if have.size:
        by = have[np.argsort(dist[have])]
        for f in (0.2, 0.5, 0.85):
            part = by[int(f * (by.size - 1)) : int(f * (by.size - 1)) + max(1, by.size // 10)]
            q = int(part[np.argmax(n_ok[part])])
            name = "%s_%s" % (sta1[q], sta2[q])
            with step.figure("pair_" + name):
                pair(cfg, step, q, name, float(dist[q]), freqs, ref, m, ok, ok_u)


def imported_curves(cfg, step):
    """Draw the supplied station-pair measurements, and the two input sets when merging."""
    from ..inversion.run import read_table

    combined = read_table(step.path("dispersion.csv"))
    merging = cfg["dispersion"]["merge"]
    sources = [(combined, "steelblue", "Imported")]
    if merging:
        sources = [
            (read_table(step.path("measured_dispersion.csv")), "gray65", "Measured"),
            (read_table(step.path("imported_dispersion.csv")), "steelblue", "Imported"),
        ]
    freqs = np.unique(combined["frequency_hz"])
    kinds = [(v, title) for v, title in (("u_kms", "Group"), ("c_kms", "Phase")) if np.isfinite(combined[v]).any()]
    period_axis = style.by_period(freqs)

    def ordered(f, values):
        x = 1 / f if period_axis else f
        order = np.argsort(x)
        return x[order], values[order]

    def make(cv, relief):
        fig = cv.fig
        for i, (v, title) in enumerate(kinds):
            cv.at(i * 9.6, 0)
            values = combined[v][np.isfinite(combined[v])]
            lo, hi = values.min(), values.max()
            for tab, _, _ in sources:
                val = tab[v][np.isfinite(tab[v])]
                if val.size:
                    lo, hi = min(lo, val.min()), max(hi, val.max())
            pad = 0.07 * (hi - lo) + 0.005 * hi
            ax, xlabel = band_axis(freqs, 8, (lo - pad, hi + pad), 6.5)
            for j, (tab, colour, _) in enumerate(sources):
                pairs = {}
                for row in tab[np.isfinite(tab[v])]:
                    pairs.setdefault((row["sta1"], row["sta2"]), []).append(row)
                keys = sorted(pairs)
                some = np.unique(np.linspace(0, len(keys) - 1, min(len(keys), CURVES)).astype(int))
                lines = []
                for k in some:
                    a = np.array(pairs[keys[k]], dtype=tab.dtype)
                    x, y = ordered(a["frequency_hz"], a[v])
                    if len(x) == 1:
                        fig.plot(x=x, y=y, style="c0.06c", fill=colour, **ax.at)
                    else:
                        lines.append((x, y))
                if lines:
                    fig.plot(data=segments(cv, "import%d_%d" % (i, j), lines), pen="0.35p,%s" % colour, **ax.at)
            med = np.array(
                [
                    (f, np.median(combined[v][(combined["frequency_hz"] == f) & np.isfinite(combined[v])]))
                    for f in freqs
                    if np.isfinite(combined[v][combined["frequency_hz"] == f]).any()
                ]
            )
            x, y = ordered(*med.T)
            fig.plot(x=x, y=y, style="c0.12c", fill="black", pen="0.5p,black", **ax.at)
            if len(x) > 1:
                fig.plot(x=x, y=y, pen="1p,black", **ax.at)
            wave = "Love " if cfg["data"]["wave"] == "love" else ""
            ax.frame(fig, xlabel, wave + title.lower() + " velocity (km/s)" if wave else title + " velocity (km/s)")
            legend(
                ax,
                fig,
                [line("0.8p," + c, label) for tab, c, label in sources if np.isfinite(tab[v]).any()]
                + [symbol("c", 0.15, "black", "0.5p,black", "Median")],
                "TL" if y[-1] > y[0] else "TR",
            )

    return G.draw(cfg, make, step.fig("dispersion"), step.say)


def fj_reference(cfg, ref, longest, out, log=print):
    """ref: see read; longest: wavelength (km) of the dashed line, None without it."""
    c, x, image = ref["fj_c"], *rows(ref["freqs"], ref["fj_image"])
    image = image / (image.max(axis=1, keepdims=True) + 1e-30)
    love = cfg["data"]["wave"] == "love"

    def make(cv, relief):
        fig = cv.fig
        ax, xlabel = band_axis(ref["freqs"], 12.0, (c[0], c[-1]), 6.5)
        cpt = cv.cpt("spectrum", colours.SPECTRUM, 0, 1)
        ax.image(fig, x, c, image, cpt)
        if longest:
            edge = np.geomspace(*ax.x, 200)
            f = 1 / edge if style.by_period(ref["freqs"]) else edge
            fig.plot(x=edge, y=longest * f, pen="1.2p,#1414ff,6_4", **ax.at)
        for pen in ("2p,white", "0.8p,black"):
            fig.plot(x=x, y=rows(ref["freqs"], ref["c"])[1], pen=pen, **ax.at)
        ax.frame(fig, xlabel, "%s velocity (km/s)" % ("Love phase" if love else "Phase"))
        ax.title(fig, "ZR-RZ" if ref.get("fj_correlations") == "ZR-RZ" else ("TT" if love else "ZZ"))
        cv.colorbar(5, 8, 9, cmap=cpt, position="JMR+o0.35c/0c+w5c/0.28c", frame=["xa0.2+lNormalised amplitude"],
                    **ax.at)  # fmt: skip

    return G.draw(cfg, make, out, log)


def local_line(cfg, ref, out, log=print):
    """Reference pseudosection and six evenly spaced local spectra (Pasquet & Bodet 2017, SWIP)."""
    local = ref["local"]
    pos, f, c, v = local["position_km"], local["freqs"], local["c"], ref["fj_c"]
    some = np.unique(np.linspace(0, len(pos) - 1, min(6, len(pos))).round().astype(int))
    alias = local["alias_hz"]
    fallback = ~local["picked"]
    local_pen, array_pen, alias_pen = "0.9p,black", "1.1p,#1f4e9c,5_3", "1p,#8e44ad,2_3"
    w, h, gap, row = 6.2, 3.2, 1.8, 4.2
    total = 3 * w + 2 * gap
    x0, y0 = 1.8, 1.6
    xlabel, ylabel = "Frequency (Hz)", "Phase velocity (km/s)"
    if cfg["data"]["wave"] == "love":
        ylabel = "Love phase velocity (km/s)"

    def make(cv, relief):
        fig = cv.fig
        cv.at(x0, y0 + 10.3)
        section = Panel((pos[0], pos[-1]), (f[0], f[-1]), total, 2.8, log="y")
        velocity = cv.cpt("local_velocity", colours.VELOCITY, *maps.rounded_range(np.nanmin(c), np.nanmax(c)))
        section.image(fig, pos, f, c, velocity)
        for i in some:
            fig.plot(x=[pos[i]] * 2, y=section.y, pen="0.5p,gray30,2_3", **section.at)
        if np.isfinite(alias):
            fig.plot(x=section.x, y=[alias] * 2, pen=alias_pen, **section.at)
        section.frame(fig, "Distance along line (km)", xlabel)
        section.title(fig, "Local reference")
        section.title(fig, "Endpoints (lon, lat): (%.4f, %.4f) to (%.4f, %.4f)" % (
            local["lon"][0], local["lat"][0], local["lon"][-1], local["lat"][-1]), side="R")  # fmt: skip
        cv.colorbar(4, 8, 9, cmap=velocity, position="JMR+o0.3c/0c+w2.7c/0.28c",
                    frame=["xaf+l" + ylabel], **section.at)  # fmt: skip

        spectrum = cv.cpt("local_spectrum", colours.SPECTRUM, 0, 1)
        for j, i in enumerate(some):
            cv.at(x0 + (j % 3) * (w + gap), y0 + (row if j < 3 else 0))
            ax = Panel((f[0], f[-1]), (v[0], v[-1]), w, h, log="x")
            ax.image(fig, f, v, local["image"][i], spectrum)
            for curve, pen in ((local["array_c"], array_pen), (c[i], local_pen)):
                fig.plot(x=f, y=curve, pen="2p,white", **ax.at)
                fig.plot(x=f, y=curve, pen=pen, **ax.at)
            if np.isfinite(alias):
                fig.plot(x=[alias] * 2, y=ax.y, pen=alias_pen, **ax.at)
            if fallback[i].any():
                fig.plot(x=f[fallback[i]], y=c[i, fallback[i]], style="c0.13c", pen="0.7p,black", fill="white", **ax.at)
            ax.frame(fig, xlabel if j + 3 >= len(some) else "", ylabel if j % 3 == 0 else "")
            ax.title(fig, "%.2f km (%.4f, %.4f)" % (pos[i], local["lon"][i], local["lat"][i]))
            if j == min(2, len(some) - 1):
                cv.colorbar(4, 8, 9, cmap=spectrum, position="JMR+o0.3c/0c+w3c/0.28c",
                            frame=["xa0.2+lNormalised amplitude"], **ax.at)  # fmt: skip

        entries = [line(local_pen, "Local reference"), line(array_pen, "Whole-array reference")]
        if np.isfinite(alias):
            entries.append(line(alias_pen, "Spatial alias onset"))
        if fallback.any():
            entries.append(symbol("c", 0.13, "white", "0.7p,black", "Fallback"))
        cv.at(x0, y0 + 8.4)
        legend(Panel((0, 1), (0, 1), total, 0.1), fig, entries, "TC", ncol=len(entries), inside=False)

    return G.draw(cfg, make, out, log)


def local_maps(cfg, ref, out, log=print):
    """Phase-velocity reference at six frequencies spanning the defined band."""
    local = ref["local"]
    freq = ref["freqs"]
    defined = np.flatnonzero(np.isfinite(local["c"]).all(axis=(0, 1)))
    some = defined[np.unique(np.linspace(0, len(defined) - 1, min(6, len(defined))).round().astype(int))]
    stations = {k: dict(lon=lon, lat=lat) for k, (lon, lat) in enumerate(local["stations"])}
    layers = [(local["lon"], local["lat"], local["c"][:, :, k]) for k in some]
    names = [told(freq[k], style.by_period(freq)) for k in some]
    limits = [maps.velocity_range(layer[2]) for layer in layers]
    # Open circles identify the nodes using the whole-array reference at that frequency.
    x, y = np.meshgrid(local["lon"], local["lat"], indexing="ij")

    def overlay(i, cv, frame):
        fallback = ~local["picked"][:, :, some[i]]
        if fallback.any():
            cv.fig.plot(x=x[fallback], y=y[fallback], style="c0.10c", pen="0.6p,black", **frame.at)

    return maps.panels(
        cfg,
        layers,
        names,
        stations,
        out,
        colours.VELOCITY,
        limits,
        "Reference phase velocity (km/s)",
        overlay=overlay,
        log=log,
    )


def curves(cfg, freqs, kinds, out, log=print):
    """Side by side, for group and phase: (velocities [pair, frequency], accepted ones, reference).

    Only the phase velocity has its reference drawn: that of the group velocity is the derivative of the same curve,
    which enlarges its small bends, and only places the search window.
    """
    w, h, gap = 8.0, 6.5, 1.6
    names = ["%s%s velocity (km/s)" % ("Love " if cfg["data"]["wave"] == "love" else "", kind)
             for kind in ("group", "phase")]  # fmt: skip
    slow, fast = (float(s) for s in cfg["data"]["velocity_range_kms"])

    def make(cv, relief):
        fig = cv.fig
        for k, ((v, ok, ref), name) in enumerate(zip(kinds, names)):
            cv.at(k * (w + gap), 0)
            shown = np.where(ok.any(axis=1))[0]
            many = np.where(ok.sum(axis=0) >= FEW)[0]
            table = np.array(
                [(style.abscissa(freqs)[j], np.median(v[ok[:, j], j]), v[ok[:, j], j].std()) for j in many]
            )
            drawn = (
                ref[(ref >= slow) & (ref <= fast)] if k else ref[:0]
            )  # a reference gone astray does not set the axis
            if shown.size or not drawn.size:
                drawn = np.r_[drawn, np.percentile(v[ok] if shown.size else ref[np.isfinite(ref)], (0.5, 99.5))]
            lo, hi = drawn.min(), drawn.max()
            if many.size:
                lo, hi = min(lo, *(table[:, 1] - table[:, 2])), max(hi, *(table[:, 1] + table[:, 2]))
            pad = 0.07 * (hi - lo) + 0.005 * hi
            ax, xlabel = band_axis(freqs, w, (lo - pad, hi + pad), h)
            x, order = rows(freqs, np.arange(len(freqs)))
            if shown.size:
                some = shown[np.unique(np.linspace(0, shown.size - 1, min(shown.size, CURVES)).astype(int))]
                grey = [(x[good], v[q, order][good]) for q in some for good in [ok[q, order]]]
                fig.plot(data=segments(cv, "curves%d" % k, grey), pen="0.2p,gray70", **ax.at)
            if k:
                fig.plot(x=x, y=ref[order], pen="1.5p,%s" % colours.RED, **ax.at)
            if many.size:
                fig.plot(data=table, style="c0.13c", fill="black", error_bar="y+p0.7p+w3p", **ax.at)
            ax.frame(fig, xlabel, name[0].upper() + name[1:])
            entries = [line("0.6p,gray60", "Pairs"), symbol("c", 0.15, "black", "0.5p,black", "Median")]
            if k:
                entries.append(line("1.5p,%s" % colours.RED, "Reference"))
            legend(ax, fig, entries, ("TL" if k else "BR") if style.by_period(freqs) else "TR")

    return G.draw(cfg, make, out, log)


def pair(cfg, step, q, name, dist, freqs, ref, m, ok, ok_u):
    with h5py.File(data_dir(cfg, "2_cc", "stack.h5"), "r") as h:
        x = h["ccf"][q].astype(np.float64)
        fs, maxlag = float(h.attrs["fs"]), float(h.attrs["maxlag"])
    slow, fast = (float(v) for v in cfg["data"]["velocity_range_kms"])
    side = int(m["side"][q])
    sym = disp_pairs.one_sided(*branches(x[None, :], fs, maxlag), side)
    c_ref, u_ref = (ref.get("pair_" + k, ref[k][None])[q if "pair_" + k in ref else 0] for k in "cu")
    v = np.linspace(0.8 * slow, 1.1 * fast, 300)
    fine = image_freqs(freqs, dist, v[0])
    group, phase = images(cfg, sym, fs, dist, freqs, c_ref, fine, v)
    band = (freqs[0], min(freqs[-1], 0.45 * fs))
    t, y = waveform(sym[0], fs, band, min(maxlag, 1.6 * dist / slow + 2.0 / freqs[0]))
    what = {0: "symmetric", 1: "positive lags", -1: "negative lags"}[side]
    title = "%s, %.4g km: %s%s, %s" % (
        name.replace("_", "\u2013"),
        dist,
        "transverse, " if cfg["data"]["wave"] == "love" else "",
        what,
        style.band_text(*band, style.by_period(freqs)),
    )
    panels = (
        (
            group,
            (0, 1),
            "a0.5",
            "Squared envelope",
            "Group velocity (km/s)",
            m["u"][q],
            m["u_sigma"][q],
            ok_u[q],
            u_ref,
        ),
        (phase, (-1, 1), "a1", "Real part", "Phase velocity (km/s)", m["c"][q], m["sigma"][q], ok[q], c_ref),
    )
    w, h, gap = 7.0, 6.4, 3.1  # of the two images
    x0, y0 = 1.8, 1.6

    def make(cv, relief):
        fig = cv.fig
        cv.at(x0, y0 + h + 1.9)
        ax = Panel((0, t[-1]), (-1.15, 1.15), 2 * w + gap, 2.6)
        inside = (t >= dist / fast) & (t <= dist / slow)
        fig.plot(x=t, y=y, pen="0.6p,gray55", **ax.at)
        fig.plot(x=t[inside], y=y[inside], pen="0.9p,black", **ax.at)
        for speed, colour in ((fast, colours.RED), (slow, colours.BLUE)):
            fig.plot(x=[dist / speed] * 2, y=[-1.15, 1.15], pen="1.1p,%s,5_3" % colour, **ax.at)
        ax.frame(fig, "Lag time (s)", "Amplitude", y="a1f0.5")
        ax.title(fig, title)
        lines = [line("1.1p,%s,4_2" % c, "%g km/s" % s) for s, c in ((fast, colours.RED), (slow, colours.BLUE))]
        legend(ax, fig, lines, "TR", ncol=2, inside=False)
        for k, (image, limits, ticks, bar, ylabel, value, sigma, good, curve) in enumerate(panels):
            cv.at(x0 + k * (w + gap), y0)
            ax, xlabel = band_axis(freqs, w, (v[0], v[-1]), h)
            cpt = cv.cpt("image%d" % k, colours.SPECTRUM, *limits)
            x, columns = rows(fine, image)
            ax.image(fig, x, v, columns, cpt)
            x, r, value, sigma, good = rows(freqs, curve, value, sigma, good)
            fig.plot(x=x, y=r, pen="2.2p,white", **ax.at)
            fig.plot(x=x, y=r, pen="1p,black,5_3", **ax.at)
            bad = ~good & np.isfinite(value)
            if bad.any():
                fig.plot(x=x[bad], y=value[bad], style="x0.14c", pen="0.9p,gray40", **ax.at)
            if good.any():
                table = np.c_[x, value, np.nan_to_num(sigma)][good]
                fig.plot(data=table, style="c0.15c", fill="black", pen="0.4p,white", error_bar="y+p0.7p+w0p", **ax.at)
            ax.frame(fig, xlabel, ylabel)
            cv.colorbar(4.5, 8, 9, cmap=cpt, position="JMR+o0.3c/0c+w4.5c/0.25c", frame=["x%s+l%s" % (ticks, bar)],
                        **ax.at)  # fmt: skip
        entries = [line("1p,black,4_2", "Reference"), symbol("x", 0.14, "-", "0.9p,gray40", "Rejected"),
                   symbol("c", 0.15, "black", "0.4p,white", "Accepted")]  # fmt: skip
        legend(ax, fig, entries)

    return G.draw(cfg, make, step.fig("pair_" + name), step.say)


def images(cfg, sym, fs, dist, freqs, c_ref, fine, v):
    """Group and phase image [fine, v] of the one-sided correlation sym [1, nt] at the frequencies fine and the velocities
    v."""
    up = max(1, int(np.ceil(8 * freqs[-1] / fs)))  # 8 samples per period: enough for the linear steps of at_times
    dense = resample(sym, up * sym.shape[-1], axis=-1)
    rel = float(np.median(grid_step(freqs) / freqs))
    t = np.broadcast_to(dist / v, (len(fine), len(v)))
    # phase image as EGFAnalysisTimeFreq draws it: band-pass as wide as the step of the measurement frequencies, here
    # their median relative step, one width for the whole image
    a, largest = at_times(dense, up * fs, fine, np.log(2) / (rel / 2) ** 2, t)
    phase = np.real(a * np.exp(-1j * ftan.PHI0)) / (largest + 1e-30)
    # Group image shows the first-pass envelopes on the original branch, before time isolation.
    known = np.isfinite(c_ref)
    if known.any():
        c_fine = np.interp(np.log(fine), np.log(freqs[known]), c_ref[known])
        alphas = ftan.alpha_for_freqs(dist, fine, c_fine, cfg["disp"]["alpha_mode"])
    else:
        alphas = ftan.alpha_of(dist)
    envelope = np.abs(at_times(dense, up * fs, fine, alphas, t)[0])
    return (envelope / (envelope.max(axis=1, keepdims=True) + 1e-30)) ** 2, phase


def waveform(x, fs, band, tend):
    """The signal x in the band up to the time tend -> (times, values divided by the largest), interpolated for drawing."""
    y = sosfiltfilt(butter(4, band, btype="band", fs=fs, output="sos"), x - x.mean())
    n = int(tend * fs) + 1
    y = resample(y[:n], 4 * n)
    return np.arange(y.size) / (4 * fs), y / (np.abs(y).max() + 1e-30)


def at_times(x, fs, freqs, alpha, times):
    """The signal x [1, nt] in the Gaussian filters of analytic_bank at the times [nfreq, m], and the largest envelope of
    each filter [nfreq, 1].  Linear interpolation of the slowly varying signal that is left without the oscillation at
    the filter's frequency."""
    a = analytic_bank(x, fs, freqs, alpha)[0]
    largest = np.abs(a).max(axis=1, keepdims=True)
    turn = 2j * np.pi * freqs[:, None]
    a *= np.exp(-turn / fs * np.arange(a.shape[1]))
    return sample_at_times(a, fs, times) * np.exp(turn * times), largest


def image_freqs(freqs, dist, v_slow, max_n=1500):
    """Frequencies of an image column by column: the phase dist f / c changes by at most 1/8 cycle between columns
    at the slowest velocity, so that the branches are drawn without aliasing."""
    dlnf = v_slow / (8.0 * dist * freqs[-1])
    n = int(min(max_n, max(len(freqs), np.ceil(np.log(freqs[-1] / freqs[0]) / dlnf) + 1)))
    return np.geomspace(freqs[0], freqs[-1], n)
