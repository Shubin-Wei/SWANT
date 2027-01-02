"""Power spectral density of the records, hour by hour, as in McNamara & Buland (2004) (PQLX, ObsPy's PPSD): segments of a
quarter of an hour overlapping by three quarters, their linear trend removed, tapered (10 % cosine) and averaged (Welch);
then the mean over intervals of a fraction of an octave.  In dB: 10 log10 of (m/s)^2/Hz where swant clean removed the
instrument response, otherwise of counts^2/Hz.  The power of two horizontal components is their mean.

swant clean writes (1_clean/data):
  psd/YYYY-MM-DD.h5   psd [station, hour, frequency] float16, NaN in hours with fewer than half of their segments free of gaps;
                      frequency_hz, stations; attribute revision: that of the cleaned day it is of
  spectra.csv         one day of one station before (the raw records) and after swant clean: the median over the hours;
                      the station with the middle level of all, on the day with most of its hours
"""

import csv
import os
from concurrent.futures import ThreadPoolExecutor

import h5py
import numpy as np
from scipy.signal.windows import tukey

from .records import DAY

SEGMENT = 900.0  # s
PER_HOUR = 13  # segments
PER_OCTAVE = 8  # intervals of an octave in the files
LOWEST = 10.0  # periods in a segment at the lowest frequency


def intervals(fs, per_octave=PER_OCTAVE):
    """Middle frequencies (Hz) of the intervals, from LOWEST / SEGMENT to half the sampling rate fs; none below 0.024 Hz."""
    lo = LOWEST / SEGMENT
    n = max(0, int(per_octave * np.log2(0.5 * fs / lo)))
    return lo * 2 ** ((np.arange(n) + 0.5) / per_octave)


def band(cfg):
    """The correlation band (Hz) of the configuration, or the whole range of swant clean while it has none yet."""
    cc, fs = cfg["cc"], float(cfg["clean"]["fs_hz"])
    return float(cc["fmin_hz"] or LOWEST / SEGMENT), float(cc["fmax_hz"] or 0.4 * fs)


def hourly(x, fs, per_octave=PER_OCTAVE):
    """The day x [sample] or [component, sample], NaN in gaps -> psd in dB [24, intervals(fs)]."""
    n, length = int(round(SEGMENT * fs)), 3600 * fs + 1e-6  # samples of a segment and of an hour
    first = np.linspace(0, int(length) - n, PER_HOUR).round().astype(int)
    taper = tukey(n, 0.2).astype(np.float32)
    t = np.linspace(-1, 1, n, dtype=np.float32)
    f = np.fft.rfftfreq(n, 1 / fs)
    middle = intervals(fs, per_octave)
    half = 2 ** (0.5 / per_octave)
    lo = np.searchsorted(f, middle / half)
    hi = np.maximum(np.searchsorted(f, middle * half), lo + 1)
    out = np.full((24, middle.size), np.nan)
    for hour in range(24):
        start = int(hour * length)
        s = np.stack([np.atleast_2d(x)[:, start + a : start + a + n] for a in first])
        s = s[np.isfinite(s).all(axis=(1, 2))]
        if len(s) < PER_HOUR / 2:
            continue
        s = s - s.mean(axis=-1, keepdims=True)
        s -= (s @ t)[..., None] / (t @ t) * t
        power = (np.abs(np.fft.rfft(s * taper, axis=-1)) ** 2).mean(axis=(0, 1)) * 2 / (fs * (taper @ taper))
        total = np.r_[0, np.cumsum(power, dtype=np.float64)]
        out[hour] = 10 * np.log10((total[hi] - total[lo]) / (hi - lo) + 1e-300)
    return out


def write_day(day, out, threads):
    """The file out of the cleaned day (a file of swant clean), unless it is there already."""
    with h5py.File(day, "r") as h:
        revision, fs, stations = h.attrs.get("revision", ""), float(h.attrs["fs"]), h["stations"][:]
        if os.path.exists(out):
            with h5py.File(out, "r") as old:
                if old.attrs["revision"] == revision:
                    return
        with ThreadPoolExecutor(threads) as ex:
            psd = list(ex.map(lambda k: hourly(h["data"][k], fs), range(len(stations))))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with h5py.File(out + ".tmp", "w") as h:
        h["psd"], h["frequency_hz"], h["stations"] = np.array(psd, np.float16), intervals(fs), stations
        h.attrs["revision"] = revision
    os.replace(out + ".tmp", out)


def _daily_levels(folder, band):
    of_days, best, counts = {}, {}, {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
        with h5py.File(os.path.join(folder, name), "r") as h:
            f = h["frequency_hz"][:]
            part = h["psd"][:, :, (f >= band[0]) & (f <= band[1])].astype(np.float32)
            for s, v in zip(h["stations"][:].astype(str), part):
                if np.isfinite(v).any():
                    of_days.setdefault(str(s), []).append(np.nanmedian(v))
                    hours = int(np.isfinite(v).any(axis=1).sum())
                    counts[str(s)] = counts.get(str(s), 0) + hours
                    best[str(s)] = max(best.get(str(s), (0, "")), (hours, name[:-3]), key=lambda b: b[0])
    return of_days, best, counts


def levels(folder, band):
    """Of the files in folder {station: median level (dB) over the band (Hz), the hours and the days}, {station: the day
    with the most hours}."""
    of_days, best, _ = _daily_levels(folder, band)
    return {s: float(np.median(v)) for s, v in of_days.items()}, {s: day for s, (_, day) in best.items()}


def levels_of_longest(folder, band, share):
    """levels of the stations with at least this share of the hours of the one recorded longest."""
    daily, _, hours = _daily_levels(folder, band)
    return {s: float(np.median(v)) for s, v in daily.items() if hours[s] >= share * max(hours.values())}


def write_station_summary(path, folder, band, hours, log):
    """One row per station, with the median of daily levels and its scatter in dB."""
    daily, _, counts = _daily_levels(folder, band)
    level = {s: float(np.median(v)) for s, v in daily.items()}
    centre = np.median(list(level.values())) if level else np.nan
    delta = {s: v - centre for s, v in level.items()}
    # The same robust standard deviation as the spatial QC in disp_qc.
    mad = 1.4826 * np.median(np.abs(list(delta.values()))) if delta else np.nan
    with open(path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["station", "hours", "psd_hours", "median_db", "relative_db", "day_mad_db"])
        for s, h in sorted(hours.items()):
            values = []
            if s in level:
                scatter = 1.4826 * np.median(np.abs(np.array(daily[s]) - level[s]))
                values = ["%.2f" % level[s], "%.2f" % delta[s], "%.2f" % scatter if len(daily[s]) > 1 else ""]
            writer.writerow([s, "%.2f" % h, counts.get(s, 0), *(values or ["", "", ""])])
    unusual = sorted(delta, key=lambda s: -abs(delta[s]))
    for s in [s for s in unusual if abs(delta[s]) > 3 * mad][:5]:
        log("  %s: noise level %+.2f dB relative to array median (see station_noise.csv)" % (s, delta[s]))


def read(folder, stations):
    """Of the stations from the files in folder -> (first day (s since 1970), frequencies, psd [station, hour from
    the first day, frequency])."""
    names = sorted(os.listdir(folder))
    start = [float(np.datetime64(n[:-3]).astype("datetime64[s]").astype(np.int64)) for n in names]
    out = None
    for name, t in zip(names, start):
        with h5py.File(os.path.join(folder, name), "r") as h:
            if out is None:
                f = h["frequency_hz"][:]
                out = np.full((len(stations), 24 * int(round((start[-1] - start[0]) / DAY) + 1), f.size), np.nan)
            row = {s: k for k, s in enumerate(h["stations"][:].astype(str))}
            hour = 24 * int(round((t - start[0]) / DAY))
            for k, s in enumerate(stations):
                if s in row:
                    out[k, hour : hour + 24] = h["psd"][row[s]]
    return start[0], f, out


def middle(level):
    """The station with the middle one of the levels {station: dB}."""
    order = sorted(level, key=level.get)
    return order[(len(order) - 1) // 2]


def write_spectra(path, station, day, raw, raw_fs, clean, fs):
    """spectra.csv from the day of the station: raw records at raw_fs, cleaned ones at fs (Hz)."""
    fine = 24  # intervals of an octave
    f = intervals(raw_fs, fine)
    before, after = (hourly(x, rate, fine) for x, rate in ((raw, raw_fs), (clean, fs)))
    if not np.isfinite(before).any():  # gaps that swant clean filled are left in the raw records
        return
    before, after = np.nanmedian(before, axis=0), np.nanmedian(after, axis=0)
    after = np.r_[after, np.full(f.size - after.size, np.nan)]
    with open(path, "w") as fh:
        fh.write("station,day,frequency_hz,before_db,after_db\n")
        for row in zip(f, before, after):
            fh.write("%s,%s,%.6g,%s,%s\n" % (station, day, row[0], *("%.2f" % v if v == v else "" for v in row[1:])))
