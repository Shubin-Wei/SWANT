"""swant init: a configuration file with the numbers suggested for this array.

The suggestions follow from the station geometry, the sampling rates of the records and the velocity range the user
gives (DEFAULT_VELOCITY if none); each one is written into the file with the rule that gave it, and every one may be
changed:

  fmin  two-station measurements need the path to be at least disp.min_wavelengths (2) wavelengths long (Bensen
        et al. 2007; Luo et al. 2015): the longest pair r_max measures down to f = 2 v_fast / r_max; the
        measurement band for arrays longer than 100 km also starts at or above 1 / 150 s. Though regional
        maps often stop at 40 s, longer-period noise is needed to resolve the cycle count of long paths
        (Bensen et al. 2007, doi:10.1111/j.1365-246X.2007.03374.x, sections 4.2 and 5, fig. 1: 7-150 s;
        Lin et al. 2008, doi:10.1111/j.1365-246X.2008.03720.x, sections 2 and 4: 5-100 s for maps to 40 s;
        Guo et al. 2015, doi:10.1016/j.epsl.2015.01.044, section 2: 5-150 s for maps to 40 s).
        The default upper period follows the broadband noise example. Raising cc.fmin_hz or disp.fmin_hz
        can reject entire paths longer than five wavelengths at the lowest usable frequency
        (1 / (2 x disp.reference_error), 0.1 by default; swant.dispersion, step 5).
        The correlation band starts lower by the half-gain width of the Gaussian filter, x (1 - sqrt(ln 2 / alpha));
  fs    the lowest whole-number rate, reachable from every raw rate by an integer factor, whose band holds the
        frequency at which also neighbouring stations (the median spacing d) are min_wavelengths apart at v_fast:
        f = 2 v_fast / d, x (1 + sqrt(ln 2 / alpha)) as for fmin.  Above it no further path joins the measurements,
        while the cleaned days grow with fs (stations x days x 86400 x fs x 4 bytes); the highest such rate when none
        reaches it.  A line: f = v_fast / (2 d), above which its F-J spectrum, the default reference of swant disp, is
        spatially aliased (Wang et al. 2019, eq. 14; reference.line_alias_frequency), a quarter of the other;
  fmax  Nyquist sampling theorem: 0.4 fs (the anti-alias low-pass is at 0.8 x Nyquist); where the measurements
        actually end is set by the data (signal-to-noise ratio, quality control of swant disp);
  maxlag  r_max / (0.6 v_slow) + 4 / fmin: the group velocity of strongly dispersive layers can be well below the
        slowest phase velocity (0.6: an empirical margin), and four periods after the arrival give the noise window;
  segment  max(2.5 maxlag, 10 / fmin): longer than twice the lag window (circular correlation) and ten periods;
  dates  the run of consecutive UTC days with the most station-days (the deployment), of the days on which at least
        two stations recorded (one alone gives no correlation): records on other days (a logger clock that was not set,
        days of installation or retrieval elsewhere) are listed but not used;
  substack_hours  24 h, the daily correlations of Bensen et al. (2007), when the median pair recorded together for
        at least 3 days (the jackknife error of swant disp needs 3 sub-stacks); for shorter deployments the longest
        of 12, 8, 6, 4, 3, 2, 1 h that gives the median pair 3; the hours the two stations of each pair recorded
        together are counted on an hourly grid.  The log lists, for each length, the pairs with fewer than 3
        sub-stacks (not measured) and the size of the correlation days.
"""

import math
import os
import textwrap
from collections import defaultdict

import numpy as np

from . import config as C
from . import geo, horizontals, read_correlations, resources, stations, waveforms
from . import records as R

SUBSTACKS = (24, 12, 8, 6, 4, 3, 2, 1)  # whole divisors of a day: the sub-stacks of every day line up
HALF = math.sqrt(math.log(2) / 5.0)  # sqrt(ln 2 / alpha), alpha = 5 of the short paths (swant.ftan.alpha_of)


def _up(x, step):
    return step * math.ceil(x / step - 1e-9)


def _down3(x):
    """x rounded down to 3 significant digits (rounding up could pass the limit 0.4 x fs of config.check_fs)."""
    step = 10.0 ** (math.floor(math.log10(x)) - 2)
    return float("%.3g" % (math.floor(x / step + 1e-9) * step))


def suggest(table, rates, vrange, min_wavelengths=2.0, array="areal"):
    """-> {key: (value, rule)}, the geometry."""
    names = sorted(table)
    lon = np.array([table[n]["lon"] for n in names])
    lat = np.array([table[n]["lat"] for n in names])
    iu, ju = np.triu_indices(len(names), 1)
    d = np.atleast_1d(geo.geodesic_km(lon[iu], lat[iu], lon[ju], lat[ju])[0])
    rmax, dnn = float(d.max()), float(np.median(geo.nearest_neighbour_km(lon, lat)))
    v0, v1 = float(vrange[0]), float(vrange[1])
    out = {}
    f_lo = min_wavelengths * v1 / rmax
    rule = "%g x v_fast %g km/s / longest pair %.3f km = %.4g Hz" % (min_wavelengths, v1, rmax, f_lo)
    if rmax > REGIONAL_KM:
        floor = 1 / REGIONAL_MAX_PERIOD_S
        if f_lo < floor:
            rule += "; the regional %g s broadband noise limit sets the lower measurement frequency to %.4g Hz" % (
                REGIONAL_MAX_PERIOD_S,
                floor,
            )
            f_lo = floor
        else:
            rule += (
                "; the distance limit is at or above the regional 1 / %g s measurement limit" % REGIONAL_MAX_PERIOD_S
            )
    fmin = geo.nice_number(f_lo * (1 - HALF), "down", geo.ROUND)
    rule += ", x (1 - %.3f), rounded down to 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k" % HALF
    if rmax > REGIONAL_KM:
        rule += (
            "; keep long periods for resolving the cycle count even for maps to 40 s: raising cc.fmin_hz or "
            "disp.fmin_hz can reject paths longer than 1 / (2 x disp.reference_error) wavelengths (5 by default). "
            "For longer periods lower cc.fmin_hz for the filter width, review cc.maxlag_s and cc.segment_s, "
            "and set disp.fmin_hz if needed; rerun clean when removing responses"
        )
    out["cc.fmin_hz"] = (fmin, rule)
    lo = min(rates)
    cand = [
        lo / q
        for q in range(1, int(lo) + 1)
        if abs(lo / q - round(lo / q)) < 1e-6 and all(abs(r / (lo / q) - round(r / (lo / q))) < 1e-6 for r in rates)
    ]
    if not cand and any(waveforms.decimation(r, lo) is None for r in rates):
        raise ValueError(
            "the raw sampling rates %s Hz have no common rate that each reaches by a whole factor (swant clean only "
            "decimates): leave the records of one rate out of the raw folder, or resample them first"
            % sorted(set(rates))
        )
    if array == "line":
        f_hi = v1 / (2 * dnn) * (1 + HALF)
        limit = (
            "the F-J spectrum of a line is spatially aliased above v_fast / (2 x median spacing %.3f km) (Wang et al. "
            "2019, eq. 14), x (1 + %.3f) = %.4g Hz" % (dnn, HALF, f_hi)
        )
    else:
        f_hi = min_wavelengths * v1 / dnn * (1 + HALF)
        limit = (
            "neighbouring stations are %g wavelengths apart at %g x v_fast / median spacing %.3f km x (1 + %.3f) = "
            "%.4g Hz" % (min_wavelengths, min_wavelengths, dnn, HALF, f_hi)
        )
    fs = float(round(min((f for f in cand if 0.4 * f >= f_hi), default=max(cand)))) if cand else float(lo)
    out["clean.fs_hz"] = (
        fs,
        "%s: the lowest whole rate reachable from the raw rates %s by integer decimation with 0.4 x it at or above "
        "that, or the highest if none; raise it for shallower targets (depth about v / 3f) if the correlations are "
        "coherent there" % (limit, sorted(set(rates))),
    )
    fmax = _down3(0.4 * fs)
    out["cc.fmax_hz"] = (
        fmax,
        "0.4 x suggested clean.fs_hz %g Hz, rounded down to 3 significant digits; this is a sampling limit. "
        "Keep it at or below 0.4 x the actual rate and choose the band for your target" % fs,
    )
    if fmax <= fmin * 1.5:
        raise ValueError(
            "the suggested band %.3g-%.3g Hz is too narrow: the records (%g Hz) are too coarse for an array whose "
            "longest pair is %.3f km at velocities up to %g km/s; check the velocity range" % (fmin, fmax, fs, rmax, v1)
        )
    lag = geo.nice_number(rmax / (0.6 * v0) + 4 / fmin, "up", geo.ROUND)
    out["cc.maxlag_s"] = (
        lag,
        "longest pair %.3f km / (0.6 x %g km/s) + 4 / fmin, rounded up to 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k; "
        "allows for slow group arrivals and a noise window" % (rmax, v0),
    )
    seg = geo.nice_number(max(2.5 * lag, 10 / fmin), "up", geo.ROUND)
    out["cc.segment_s"] = (
        seg,
        "max(2.5 x maxlag, 10 / fmin), rounded up to 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k; "
        "keeps positive and negative lags separate",
    )
    return out, dict(stations=len(names), longest_pair_km=rmax, median_spacing_km=dnn)


def common_hours(recs, names):
    """-> (hours both stations of each pair recorded [i, j] for names i, j, {UTC day number: stations with records}).
    The records on an hourly UTC grid (the fraction of each hour covered)."""
    cover = [defaultdict(float) for _ in names]
    for c, n in zip(cover, names):
        for r in recs[n]:
            for h in range(int(r["start"] // 3600), int(math.ceil(r["end"] / 3600))):
                c[h] += min(r["end"], 3600.0 * (h + 1)) - max(r["start"], 3600.0 * h)
    hours = sorted(set().union(*cover))
    col = {h: k for k, h in enumerate(hours)}
    F = np.zeros((len(names), len(hours)), np.float32)
    for i, c in enumerate(cover):
        F[i, [col[h] for h in c]] = np.minimum(np.array(list(c.values())) / 3600.0, 1.0)
    per_day = defaultdict(int)  # UTC day number -> stations with records
    for c in cover:
        for d in {h // 24 for h in c}:
            per_day[d] += 1
    return F @ F.T, dict(per_day)


def overlap_hours(common):
    """Estimated hours of simultaneous recordings, for pairs with any overlap."""
    iu, ju = np.triu_indices(common.shape[0], 1)
    t = common[iu, ju]
    return t[t > 0]


def substack_estimate(t, per_day, h, nlag):
    pairs = sum(n * (n - 1) // 2 for n in per_day.values())
    return int((t / h < 3).sum()), pairs * (24 // h) * nlag * 4 / 1e9


def substack(common, per_day, nlag):
    """-> (suggested sub-stack hours, rule, table): see the module text; per_day {UTC day number: stations}."""
    t = overlap_hours(common)
    if not (t >= 3.0).any():
        raise R.DataError("no two stations recorded together for 3 hours")
    med = float(np.median(t))
    sub = next((h for h in SUBSTACKS if med / h >= 3), SUBSTACKS[-1])
    table = [(h, *substack_estimate(t, per_day, h, nlag)) for h in SUBSTACKS]
    how = (
        "daily sub-stacks (Bensen et al. 2007)"
        if sub == 24
        else "the longest sub-stack estimated to give it 3, or 1 h if none does"
    )
    return sub, "the median pair recorded together for %.0f h: %s (among pairs with overlap)" % (med, how), table


def runs(days):
    """UTC day numbers -> the runs of consecutive days [[day, ...], ...]."""
    days = sorted(days)
    out, k0 = [], 0
    for k in range(1, len(days) + 1):
        if k == len(days) or days[k] != days[k - 1] + 1:
            out.append(days[k0:k])
            k0 = k
    return out


def deployment(per_day):
    """-> (first, last) UTC day number of the run of consecutive days with the most station-days."""
    best = max(runs(per_day), key=lambda run: sum(per_day[d] for d in run))
    return best[0], best[-1]


def within(recs, first, last):
    """The records cut to the UTC days first..last (day numbers); stations without records there left out."""
    lo, hi = first * R.DAY, (last + 1) * R.DAY
    out = {}
    for n, rs in recs.items():
        kept = [
            dict(r, start=max(r["start"], lo), end=min(r["end"], hi)) for r in rs if r["end"] > lo and r["start"] < hi
        ]
        if kept:
            out[n] = kept
    return out


def day_runs(per_day):
    """'1970-01-01 (1 station); 2026-09-15 to 2026-09-28 (14 days, 106-164 stations)': consecutive UTC days."""
    out = []
    for run in runs(per_day):
        n = [per_day[d] for d in run]
        sta = (
            "%d station%s" % (n[0], "" if n[0] == 1 else "s")
            if min(n) == max(n)
            else "%d-%d stations" % (min(n), max(n))
        )
        first, last = R.day_name(float(run[0] * R.DAY)), R.day_name(float(run[-1] * R.DAY))
        out.append(
            "%s (%s)" % (first, sta) if len(run) == 1 else "%s to %s (%d days, %s)" % (first, last, len(run), sta)
        )
    return "; ".join(out)


def write(path, values, notes):
    """The template with `values` ({dotted key: value}) filled in, the rule of each suggestion above its line."""
    out, section = [], None
    for ln in C.template_text().splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or ":" not in s:
            out.append(ln)
            continue
        key, rest = s.split(":", 1)
        top = not ln.startswith(" ")
        if top:
            section = key if not rest.split("#", 1)[0].strip() else None
            full = key
        else:
            full = "%s.%s" % (section, key)
        if full not in values:
            out.append(ln)
            continue
        indent = ln[: len(ln) - len(ln.lstrip())]
        if full in notes:
            lines = textwrap.wrap(notes[full], 116 - len(indent) - len("# swant init: "))
            out.append("%s# swant init: %s" % (indent, lines[0]))
            out += ["%s#   %s" % (indent, more) for more in lines[1:]]
        body = "%s%s: %s" % (indent, key, _yaml(values[full]))
        comment = rest.split("#", 1)[1] if "#" in rest else None
        if comment is not None and len(body) > 31:
            out.append(indent + "#" + comment)
            out.append(body)
        else:
            out.append("%-31s #%s" % (body, comment) if comment is not None else body)
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")


def _yaml(v):
    import yaml

    return yaml.safe_dump(v, default_flow_style=True).strip().replace("\n...", "")


# Without prior velocities (docs/parameters.md): 0.9 x the lowest Vs30 of NEHRP site class D (0.18 km/s; FEMA
# 450, 2003) to 0.9 x the Vs of crystalline upper crust (about 3.5 km/s; Brocher 2005), the Rayleigh / shear ratio of a
# half-space being about 0.9.
DEFAULT_VELOCITY = (0.15, 3.2)
# A longest pair above 100 km measures waves of 50 km and more, which sense the whole crust: Rayleigh phase velocities at
# 5-40 s, from deep basins to a fast upper mantle.  The local slow bound would give correlation lags of hours.
REGIONAL_VELOCITY, REGIONAL_KM = (2.5, 4.5), 100.0
REGIONAL_MAX_PERIOD_S = 150.0
# Love waves: a fundamental mode is never faster than the shear velocity below the layers that carry it, and at short
# periods as slow as that of the top layer: the shear velocities above without the factor 0.9; to 40 s, up to that of
# the uppermost mantle (4.4-4.6 km/s, PREM: Dziewonski & Anderson 1981).
LOVE_DEFAULT, LOVE_REGIONAL = (0.15, 3.5), (2.5, 4.8)


def longest_pair_km(table):
    lon, lat = np.array([[s["lon"], s["lat"]] for s in table.values()]).T
    iu, ju = np.triu_indices(len(lon), 1)
    return float(np.max(geo.geodesic_km(lon[iu], lat[iu], lon[ju], lat[ju])[0]))


def default_velocity(love, regional):
    if love:
        return LOVE_REGIONAL if regional else LOVE_DEFAULT
    return REGIONAL_VELOCITY if regional else DEFAULT_VELOCITY


def _check_arguments(path, array, vrange):
    if array not in ("areal", "line"):
        raise ValueError("array must be areal or line")
    if vrange is not None and not 0 < vrange[0] < vrange[1]:
        raise ValueError("--velocity SLOW FAST: 0 < SLOW < FAST (km/s)")
    if os.path.exists(path):  # an edited configuration, or an input given as -o by mistake
        raise ValueError("%s exists: swant init writes a new file; give another name or remove it" % path)


def from_correlations(path, folder, station_file, out_dir, vrange=None, n_cores=None, array="areal", wave="rayleigh"):
    """swant init --correlations: the configuration for correlations read from files (swant.read_correlations)."""
    _check_arguments(path, array, vrange)
    table = stations.read_table(station_file)
    files, _ = read_correlations.read_files(folder)
    fs, one_sided, L = read_correlations.first_lag(files)
    names = sorted(table)
    ends = read_correlations.match(files, names, table)
    used = {names[k]: table[names[k]] for k in np.unique(ends[(ends >= 0).all(axis=1)])}
    if len(used) < 2:
        raise R.DataError(
            "no file of %s is between two stations of %s (evla, evlo, stla, stlo)" % (folder, station_file)
        )
    rmax = longest_pair_km(used)
    regional = rmax > REGIONAL_KM
    rule = "given" if vrange else "not given: the default of swant init for %s waves" % wave.capitalize()
    vrange = vrange or default_velocity(wave == "love", regional)
    sug, _ = suggest(used, [fs], vrange)
    lag, why = sug["cc.maxlag_s"]
    band = "; narrow it to the band the correlations were made in"
    sug = {
        "data.velocity_range_kms": ([float(v) for v in vrange], rule),
        "cc.fmin_hz": (sug["cc.fmin_hz"][0], sug["cc.fmin_hz"][1] + band),
        "cc.fmax_hz": (_down3(0.4 * fs), "0.4 x the sampling rate of the files, %g Hz%s" % (fs, band)),
        "cc.maxlag_s": (lag, why) if lag <= L / fs else (L / fs, "all the files hold; %g s would be: %s" % (lag, why)),
    }
    values = {
        "output_dir": os.path.abspath(out_dir),
        "cores": "auto" if n_cores is None else n_cores,
        "data.station_file": os.path.abspath(station_file),
        "data.array": array,
        "data.wave": wave,
        "correlations.folder": os.path.abspath(folder),
    }
    write(path, values | {k: v for k, (v, _) in sug.items()}, {k: r for k, (_, r) in sug.items()})
    print(
        "%d SAC files at %g Hz, %s, lags to %g s; %d stations of the table, longest pair %.3f km"
        % (len(files), fs, "one-sided" if one_sided else "two-sided", L / fs, len(used), rmax)
    )
    for k, (v, why) in sug.items():
        print("  %s = %s   (%s)" % (k, v, why))
    print("written: %s" % path)
    print(
        "Fill in correlations.convention (%s): what the files hold.%s\n"
        "Review the velocity range and the band. When ready: swant cc -c %s"
        % (
            ", ".join(C.CONVENTIONS),
            " Give the RR correlations in correlations.folder_rr if you have them." if wave == "love" else "",
            path,
        )
    )


def run(
    path,
    raw_dir,
    station_file,
    out_dir,
    vrange=None,
    channel="*Z",
    n_cores=None,
    array="areal",
    response=None,
    wave="rayleigh",
    horizontal=None,
):
    love = wave == "love"
    if love:
        channel = tuple(horizontal or C.defaults()["data"]["horizontal_channels"])
    given = vrange is not None
    _check_arguments(path, array, vrange)

    if response and not os.path.exists(response):
        raise ValueError("--response: %s not found" % response)
    table = stations.read_table(station_file)
    print("station table: %d stations" % len(table))
    cores = "auto" if n_cores is None else n_cores
    rows, bad = R.build_index(
        raw_dir,
        os.path.join(out_dir, "1_clean", "data", "record_index.csv"),
        resources.cores(cores)[0],
        log=lambda text: print(text, flush=True),
        table=table,
        others=R.neighbour_indexes(out_dir),
    )
    if 0 < len(bad) <= 5:
        for f, why in bad:
            print("  not a seismic record (skipped): %s (%s)" % (f, why))
    elif len(bad) > 5:
        print(
            "  %d files skipped (not seismic records): %s ..."
            % (len(bad), ", ".join(os.path.basename(f) for f, _ in bad[:5]))
        )
    if love:
        recs, _, notes, _ = horizontals.match(rows, table, channel)
    else:
        recs, notes, _ = R.match(rows, table, channel)
    for n in notes:
        print("  " + n)
    if len(recs) < 2:
        what = " and ".join(channel) if love else channel
        raise R.DataError(
            "fewer than two stations of the table have %s records under %s (channels of the records there: %s)"
            % (what, raw_dir, R.channels(rows))
        )
    _, per_day = common_hours(recs, sorted(recs))
    print("records on %s" % day_runs(per_day))
    shared = {d: n for d, n in per_day.items() if n > 1}
    if not shared:
        raise R.DataError("no two stations recorded on the same UTC day")
    first, last = deployment(shared)
    recs = within(recs, first, last)
    names = sorted(recs)
    common, per_day = common_hours(recs, names)
    print("selected deployment: stations with records per UTC day (estimated from record headers)")
    for d in range(first, last + 1):
        print("  %s: %d / %d stations" % (R.day_name(d * R.DAY), per_day[d], len(names)))
    rates = sorted({r[0]["fs"] for r in recs.values()})
    regional = not given and longest_pair_km({n: table[n] for n in recs}) > REGIONAL_KM
    if not given:
        vrange = default_velocity(love, regional)
    sug, geom = suggest({n: table[n] for n in recs}, rates, vrange, array=array)
    if not given:
        sug["data.velocity_range_kms"] = (
            list(vrange),
            (
                "not given: %s waves of 5-40 s in the crust and upper mantle, the longest pair being over 100 km; "
                % wave.capitalize()
                if regional
                else "not given: stiff soil (%sthe lowest Vs30 of NEHRP class D) to crystalline upper crust (%sVs "
                "3.5 km/s); " % (("", "") if love else ("0.9 x ", "0.9 x "))
            )
            + "refine the range after inspecting 2_cc/figures/ccf_image.png and dispersion results; "
            "review cc.maxlag_s and cc.segment_s before shortening the window (https://shubin-wei.github.io/SWANT/en/init_rules.html)",
        )
    sug["data.start_date"] = (
        R.day_name(first * R.DAY),
        "first day of the run of consecutive days with the most station-days, at least two stations on each",
    )
    sug["data.end_date"] = (R.day_name(last * R.DAY), "its last day: records on other days are not used")
    nlag = (1 + love) * (2 * int(round(sug["cc.maxlag_s"][0] * sug["clean.fs_hz"][0])) + 1)  # TT and RR
    sub, rule, sub_table = substack(common, per_day, nlag)
    sug["cc.substack_hours"] = (sub, rule)
    values = {
        "output_dir": os.path.abspath(out_dir),
        "cores": cores,
        "data.raw_dir": os.path.abspath(raw_dir),
        "data.station_file": os.path.abspath(station_file),
        "data.array": array,
        **({"data.wave": "love", "data.horizontal_channels": list(channel)} if love else {"data.channel": channel}),
        "data.velocity_range_kms": [float(vrange[0]), float(vrange[1])],
    }
    if response:
        values["data.response"] = os.path.abspath(response)
    values.update({k: v for k, (v, _) in sug.items()})
    write(path, values, {k: r for k, (_, r) in sug.items()})
    print(
        "%d stations with records, longest pair %.3f km, median station spacing %.3f km"
        % (geom["stations"], geom["longest_pair_km"], geom["median_spacing_km"])
    )
    for k, (v, rule) in sug.items():
        print("  %s = %s   (%s)" % (k, v, rule))
    print(
        "  sub-stack hours: estimated overlapping pairs with fewer than 3 groups, size of 2_cc/data/days:  "
        + ",  ".join("%d h: %d, %.3g GB" % row for row in sub_table)
    )
    print(
        "the lowest suggested frequency senses the ground down to about %.3g km, a third of its wavelength"
        % (vrange[1] / (3 * sug["cc.fmin_hz"][0]))
    )
    nsd, fs = sum(per_day.values()), sug["clean.fs_hz"][0]
    print(
        "the cleaned days will take about %.3g GB (%d station-days x 86400 s x %g Hz x %d bytes); a lower "
        "clean.fs_hz, with cc.fmax_hz at most 0.4 x it, takes proportionally less. Frequencies far above v / (3 z), "
        "with z the shallowest depth of interest and v the velocity there, are not needed"
        % (nsd * 86400 * fs * 4 * (1 + love) / 1e9, nsd, fs, 4 * (1 + love))
    )
    print("written: %s" % path)
    print(
        "Review the REQUIRED inputs and REVIEW settings, especially the velocity range, dates, response, sampling rate\n"
        "and band.\n"
        "Keep the ADVANCED defaults for the first run. All settings: https://shubin-wei.github.io/SWANT/en/parameters.html\n"
        "When ready: swant clean -c %s" % path
    )
