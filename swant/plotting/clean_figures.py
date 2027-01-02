"""Figures of step 1 (1_clean/figures):

stations.png      all table stations, distinguishing those with cleaned data
spectrogram.png   the power spectral density of the cleaned records (swant.psd) against time and frequency (or period, swant.periods), a row with its
                  own colours for each of three stations: of those recorded longest, the ones with the lowest, the middle and
                  the highest median level in the correlation band, over the days they recorded.  A column for every hour, or the median of every day beyond HOURS hours; blank: no
                  data
spectra.png       the power spectral density of one day of a station before and after swant clean (data/spectra.csv), each
                  relative to its median in the correlation band: the raw records are in counts, and the cleaned ones in
                  m/s when the instrument response was removed
"""

import csv
import os

import numpy as np

from .. import psd
from .. import stations as ST
from . import colours, maps, style
from . import gmt as G
from .axes import Panel, dates, legend, line

HOURS = 2400  # columns of the image at most, for display
LONG = 0.9  # of the hours of the station recorded longest: those of the spectrogram


def make(cfg, step):
    sta = ST.read_csv(step.path("stations_used.csv"))
    with step.figure("stations"):
        unused = {name: s for name, s in ST.read_table(cfg["data"]["station_file"]).items() if name not in sta}
        maps.station_map(cfg, sta, step.fig("stations"), step.say, unused=unused)
    if not os.path.isdir(step.path("psd")):  # results of an earlier version, or a low clean.fs_hz
        step.say("  no power spectral densities in %s: `swant clean` writes them above 0.024 Hz" % step.data)
        return
    if not psd.levels(step.path("psd"), psd.band(cfg))[0]:
        step.say("  no power spectral densities to draw: no hour of the records without gaps")
        return
    with step.figure("spectrogram"):
        spectrogram(cfg, step)
    if os.path.exists(step.path("spectra.csv")):
        with step.figure("spectra"):
            spectra(cfg, step)


def spectrogram(cfg, step):
    band = psd.band(cfg)
    level = psd.levels_of_longest(step.path("psd"), band, LONG)
    order = sorted(level, key=level.get)
    names = list(dict.fromkeys([order[0], psd.middle(level), order[-1]]))
    t0, f, v = psd.read(step.path("psd"), names)
    there = np.flatnonzero(np.isfinite(v).any(axis=(0, 2)))
    first, last = there[0] // 24 * 24, (there[-1] // 24 + 1) * 24  # whole days
    t0, v = t0 + 3600.0 * first, v[:, first:last]
    hours = 1
    if v.shape[1] > HOURS:
        hours, v = 24, np.array([[_median(d) for d in np.split(s, s.shape[0] // 24)] for s in v])
    lo, hi = band if cfg["data"]["response"] else (0.5 * band[0], 2 * band[1])  # nothing is left outside the pre-filter
    inside = (f >= lo) & (f <= min(hi, 0.4 * float(cfg["clean"]["fs_hz"])))  # below the corner of the low-pass
    f, v = f[inside], v[:, :, inside]
    t = t0 + 3600.0 * hours * (np.arange(v.shape[1]) + 0.5)
    period = style.by_period(band)
    y = 1 / f[::-1] if period else f
    v = v[:, :, ::-1] if period else v
    fine = np.geomspace(y[0], y[-1], 300)  # smooth in frequency; in time a cell for each hour or day
    ends = t0, t0 + 3600.0 * hours * v.shape[1]
    w, h, gap = 13.0, 3.2, 0.75
    n = len(names)

    def make(cv, relief):
        fig = cv.fig
        for k, name in enumerate(names):
            cv.at(1.8, 1.6 + (n - 1 - k) * (h + gap))
            ax = Panel(ends, (y[0], y[-1]), w, h, log="y")
            image = np.array([np.interp(np.log(fine), np.log(y), row) for row in v[k]])
            lo, hi = np.nanpercentile(image, (2, 99.5))
            cpt = cv.cpt("psd%d" % k, colours.RECORDS, lo, hi)
            ax.cells(fig, t, fine, image, cpt)
            marks, label, at_marks = dates(cv, "dates", *ends, 6.5)
            ax.grid(fig, at_marks, style.nice_log_ticks(y[0], y[-1]))
            ax.frame(fig, label, "Period (s)" if period else "Frequency (Hz)", bottom=k == n - 1, x=marks)
            ax.title(fig, name)
            cv.colorbar(h, 8, 9, cmap=cpt, position="JMR+o0.3c/0c+w%.2fc/0.25c" % h,
                        frame=["x%s+lPSD (dB)" % G.ticks(lo, hi, 3)], **ax.at)  # fmt: skip

    return G.draw(cfg, make, step.fig("spectrogram"), step.say)


def _median(x):
    ok = np.isfinite(x).any(axis=1)
    return np.median(x[ok], axis=0) if ok.any() else np.full(x.shape[1], np.nan)


def spectra(cfg, step):
    with open(step.path("spectra.csv"), newline="") as fh:
        table = list(csv.DictReader(fh))
    f, before, after = (np.array([float(r[k] or "nan") for r in table])
                        for k in ("frequency_hz", "before_db", "after_db"))  # fmt: skip
    fmin, fmax = psd.band(cfg)
    band = (f >= fmin) & (f <= fmax)
    before, after = (v - np.nanmedian(v[band]) for v in (before, after))
    show = f >= 0.5 * fmin
    period = style.by_period((fmin, fmax))
    x, before, after = 1 / f[show] if period else f[show], before[show], after[show]
    lo = min(np.nanmin(before), np.nanmin(after[after > -60])) - 3
    hi = max(np.nanmax(before), np.nanmax(after)) + 3

    def make(cv, relief):
        ax = Panel((x.min() / 1.02, x.max() * 1.02), (lo, hi), 11.0, 7.0, log="x")
        looks = ("1.2p,%s" % colours.BLUE, "1.2p,%s" % colours.RED)
        for v, pen in zip((before, after), looks):
            ok = np.isfinite(v)
            cv.fig.plot(x=x[ok], y=v[ok], pen=pen, **ax.at)
        ax.frame(cv.fig, "Period (s)" if period else "Frequency (Hz)", "Relative power spectral density (dB)")
        ax.title(cv.fig, "%s, %s" % (table[0]["station"], table[0]["day"]))
        legend(ax, cv.fig, [line(p, t) for p, t in zip(looks, ("Raw record", "After swant clean"))], "TR", 2, False)

    return G.draw(cfg, make, step.fig("spectra"), step.say)
