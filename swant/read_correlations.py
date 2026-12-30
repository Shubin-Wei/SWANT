"""Step 2 (swant cc) with correlations.folder: correlations computed elsewhere, read from files into stack.h5.

Input: SAC files, one per station pair, at any depth below the folder, the way the published sets and programs write
them (EarthScope's ANCC product, NoisePy's write_sac, swant export-sac): the positions of the two stations in evla,
evlo and stla, stlo, and b the lag of the first sample (counted from the origin o when that is set and usable).  The stations of a file
are found by these positions in data.station_file, whose names and coordinates are used from then on; the names in the
headers are not (NoisePy writes none).
  two-sided  b < 0: both branches are kept; positive lags travel from evla to stla (correlations.positive_lag)
  one-sided  b = 0: folded, or one branch: written to both branches (one_sided in stack.h5)

Everything is turned to the cross-correlation C, which swant disp measures: correlations.convention says what the
files hold.  -C changes sign; a derivative is integrated over the lag, a division by i w of the spectrum (a one-sided
one after its odd extension, as C is even and its derivative odd).  The phase of the result is then measured
(swant.phase_convention): data/phase_convention.csv and the log, with a WARNING when it is not that of C.

Results in OUTPUT/2_cc/data: stack.h5 as of swant.correlate, for the pairs that have a file (count 1; attributes
convention and data_convention), stations_used.csv and input_files.csv (the files below the folders:
swant.input_lists).  There are no sub-stacks: swant disp gives no jackknife errors.
"""

import os

import numpy as np

from . import config as C
from . import geo, input_lists, resources, stack, stations
from . import phase_convention as P
from .records import DataError
from .signal import branches, grid_freqs
from .step import Step

NEAR = 0.1  # a header position belongs to a station within this fraction of the distance to that station's neighbour
# (single precision and, in published files, often rounded)


def to_correlation(y, fs, convention, one_sided):
    """Samples y of a file, two-sided [2 L + 1] or one-sided [L + 1] -> the two-sided cross-correlation [2 L + 1]."""
    y = np.asarray(y, np.float64)
    derivative = convention.endswith("dC/dt")
    if one_sided:
        y = np.concatenate([-y[:0:-1], [0.0], y[1:]]) if derivative else np.concatenate([y[:0:-1], y])
    if derivative:
        X = np.fft.rfft(y)
        w = 2 * np.pi * np.fft.rfftfreq(y.size, 1 / fs)
        X[0] = 0
        X[1:] /= 1j * w[1:]
        y = np.fft.irfft(X, y.size)
    return -y if convention.startswith("minus") else y


def read_files(folder):
    """Every SAC file below folder -> [dict(file, fs, lag0, y, event, station, dist)], the paths of the files that are not SAC."""
    from obspy.io.sac import SACTrace
    from obspy.io.sac.util import SacError

    if not os.path.isdir(folder):
        raise DataError("correlations: folder %s not found" % folder)
    out, other = [], []
    for path in input_lists.find_files(folder):
        try:
            t = SACTrace.read(path, checksize=True)
        except (SacError, OSError, ValueError, IndexError):  # (IndexError: shorter than a SAC header)
            other.append(path)
            continue
        place = t.evlo, t.evla, t.stlo, t.stla
        if None in place:
            raise DataError("%s: evla, evlo, stla, stlo (the positions of the two stations) are not set" % path)
        if not np.isfinite(t.data).all():
            raise DataError("%s: not every sample is a finite number" % path)
        fs = float("%.6g" % (1 / t.delta))
        origin = float(t.o or 0.0)
        # The ANCC-CIEI sample has a spurious o outside the trace. Its manual defines
        # b and e as the symmetric lag limits, with the reference time at lag zero.
        ignore_origin = t.iztype is None and not t.b <= origin <= t.e and abs(t.b + t.e) * fs < 0.01
        lag0 = float(t.b) if ignore_origin else float(t.b) - origin
        out.append(dict(file=path, fs=fs, lag0=lag0, y=t.data, place=place, dist=t.dist, ignored_origin=ignore_origin))
    if not out:
        raise DataError("no SAC file below %s" % folder)
    return out, other


def first_lag(files):
    """The lag 0 is at sample zero = -b fs of every file -> (sampling rate, one-sided, [zero], lag samples L)."""
    fs = files[0]["fs"]
    for r in files:
        if r["fs"] != fs:
            raise DataError("%s: %g Hz, %s: %g Hz; one rate is needed" % (files[0]["file"], fs, r["file"], r["fs"]))
        zero = -r["lag0"] * fs
        if abs(zero - round(zero)) > 0.01 or not 0 <= round(zero) < len(r["y"]) - 1:
            raise DataError(
                "%s: no sample at lag 0 (b %g s, %g Hz, %d samples)" % (r["file"], r["lag0"], fs, len(r["y"]))
            )
        r["zero"] = int(round(zero))
    one_sided = files[0]["zero"] == 0
    for r in files:
        if (r["zero"] == 0) != one_sided:
            raise DataError("one-sided and two-sided files together: %s, %s" % (files[0]["file"], r["file"]))
        after = len(r["y"]) - 1 - r["zero"]
        r["L"] = after if one_sided else min(after, r["zero"])
    return fs, one_sided, min(r["L"] for r in files)


def match(files, names, coords):
    """The stations of the files by the positions in their headers -> index [file, 2] into names, -1: none."""
    from scipy.spatial import cKDTree

    lon, lat = (np.array([coords[n][k] for n in names]) for k in ("lon", "lat"))
    xy = np.c_[geo.local_xy_km(lon, lat)]
    place = np.array([r["place"] for r in files]).reshape(-1, 2)
    place[:, 0] = lon.mean() + (place[:, 0] - lon.mean() + 180) % 360 - 180  # as the table writes it (-179.9 or 180.1)
    at = np.c_[geo.local_xy_km(place[:, 0], place[:, 1], lat.mean(), lon.mean())]
    d, i = cKDTree(xy).query(at)
    i[d > NEAR * geo.nearest_neighbour_km(lon, lat)[i]] = -1
    return i.reshape(-1, 2)


def load(cfg, folder, names, coords, say, excluded=()):
    """The correlations C of a folder between the stations names, without the excluded ones -> (sampling rate, one-sided, {(i, j): (C two-sided from i to j, i < j, file,
    the samples to measure the convention on, see as_filed)})."""
    e, maxlag = cfg["correlations"], cfg["cc"]["maxlag_s"]
    files, other = read_files(folder)
    fs, one_sided, L = first_lag(files)
    say(
        "%s: %d SAC files at %g Hz, %s, lags to %g s%s"
        % (
            folder,
            len(files),
            fs,
            "one-sided" if one_sided else "two-sided",
            L / fs,
            ", %d files that are not SAC, e.g. %s" % (len(other), other[0]) if other else "",
        )
    )
    if ignored := sum(r["ignored_origin"] for r in files):
        say("  WARNING: %d SAC files have o outside the trace and symmetric b/e; using b as the first lag" % ignored)
    if maxlag is not None:
        if round(float(maxlag) * fs) > L:
            raise C.ConfigError("cc.maxlag_s %g s: the files hold lags to %g s" % (float(maxlag), L / fs))
        L = int(round(float(maxlag) * fs))
    ends = match(files, names, coords)
    out, again, unknown, off = {}, 0, [], []
    for r, (i, j) in zip(files, ends):
        if i < 0 or j < 0:
            unknown.append(r["file"])
            continue
        if i == j or names[i] in excluded or names[j] in excluded:
            continue
        zero, m = r["zero"], r["L"]
        y, inner = r["y"][max(0, zero - m) : zero + m + 1], slice(m - L, m + L + 1)
        x = filed = to_correlation(y, fs, e["convention"], one_sided)[inner].astype(np.float32)
        if as_filed(e["convention"]) != e["convention"]:
            filed = to_correlation(y, fs, as_filed(e["convention"]), one_sided)[inner].astype(np.float32)
        if e["positive_lag"] == "stla_to_evla":
            i, j = j, i
        if i > j:
            i, j, x = j, i, x[::-1]
        d = geo.geodesic_km(*(coords[names[k]][c] for k in (i, j) for c in ("lon", "lat")))[0]
        if r["dist"] and abs(r["dist"] / d - 1) > 0.01:
            off.append("%s (%.4g km, header %.4g km)" % (r["file"], d, r["dist"]))
        if (i, j) in out:
            same = np.abs(x - out[i, j][0]).max() <= 1e-3 * np.abs(x).max()
            if not same:
                raise DataError(
                    "two different correlations of %s and %s: %s, %s (a folder holds one component and one stack, and"
                    " data.station_file all of its stations: data.exclude_stations leaves some out)"
                    % (names[i], names[j], out[i, j][1], r["file"])
                )
            again += 1
            continue
        out[i, j] = x, r["file"], filed
    if again:
        say("  %d files repeat a pair (the same correlation): one of each is used" % again)
    if unknown:
        say("  %d files between positions that are not both in data.station_file, e.g. %s" % (len(unknown), unknown[0]))
    if off:
        say(
            "  WARNING: %d files whose distance dist is more than 1 %% off the station table, e.g. %s"
            % (len(off), off[0])
        )
    if not out:
        raise DataError("no file of %s is between two stations of data.station_file" % folder)
    return fs, one_sided, out


def as_filed(convention):
    """The convention from which the samples are turned to measure their phase: a derivative stays as it is in the file,
    as the integration raises the noise at low frequencies, which hides the phase of files that hold no derivative."""
    return "C" if convention.endswith("dC/dt") else convention


def data_convention(ccf, dist, attrs, stated, vrange, love):
    """The convention that correlations, turned to C from as_filed(stated), had by their phase
    -> dict(freqs, phase, weight: phase_convention.common_phase of one lag branch, the phase from that of the stated
    convention; angle; shown: "" when the data do not decide; cancel: C taken from them has branches of opposite signs).
    C is even in the lag and its derivative odd: the average of the two branches is measured, or half their difference,
    as the branches themselves show.  With a stronger wave on one side both are left, and one of them has the wrong sign.
    Where the branches do not show it (one has no waves) a derivative is told by its phase."""
    freqs = grid_freqs(attrs["fmin"], attrs["fmax"])
    freqs = freqs[np.unique(np.linspace(0, freqs.size - 1, min(freqs.size, 24)).astype(int))]
    pos, neg = branches(ccf, attrs["fs"], attrs["maxlag"])
    even, odd = (
        dict(zip(("phase", "weight"), P.common_phase(y, dist, attrs["fs"], freqs, vrange, love)))
        for y in (0.5 * (pos + neg), 0.5 * (pos - neg))
    )
    turned = as_filed(stated)
    turn = C.CONVENTIONS[turned] - C.CONVENTIONS[stated]
    for m in (even, odd):
        angle, relative = P.combine(m["phase"], m["weight"])
        m.update(
            freqs=freqs, shown=P.shown(turned, relative) if relative else "", angle=(angle + turn + 180) % 360 - 180
        )
        m["phase"] = (m["phase"] + turn + 180) % 360 - 180
    same = P.parity(pos, neg, dist, attrs["fs"], freqs, vrange)
    if same == 0:
        same = -1 if odd["shown"].endswith("dC/dt") and even["shown"] not in ("C", "minus_C") else 1
    m = even if same > 0 else odd
    m["cancel"] = bool(m["shown"]) and not attrs["one_sided"] and (m is odd) != stated.endswith("dC/dt")
    return m


def check_convention(cfg, step, filed, dist, attrs):
    """Measure the phase of the samples filed (see load) against the stated convention and report it -> what the data
    show ("": undecided)."""
    stated, data = cfg["correlations"]["convention"], cfg["data"]
    m = data_convention(filed, dist, attrs, stated, data["velocity_range_kms"], data["wave"] == "love")
    shown = m["shown"]
    step.say(
        "phase of the surface waves: %+.0f degrees from that of %s, as the files are stated to hold (0: they do; +-90 or"
        " 180: another convention), from %d of %d frequencies"
        % (m["angle"], stated, np.isfinite(m["phase"]).sum(), m["freqs"].size)
    )
    np.savetxt(
        step.path("phase_convention.csv"),
        np.c_[m["freqs"], m["phase"], m["weight"]],
        fmt="%.6g",
        delimiter=",",
        header="frequency_hz,phase_degrees,weight",
        comments="",
    )
    if m["cancel"]:
        step.say(
            "WARNING: read as %s, the two lag branches have opposite signs and cancel in the average that swant disp"
            " measures (the phase above is that of the positive branch). C and -C are even in the lag, dC/dt and -dC/dt"
            " odd; a derivative with the same sign on both branches has to be written one-sided (b = 0)" % stated
        )
    if not shown:
        step.say(
            "WARNING: the data do not decide between the conventions (data/phase_convention.csv): the velocities rest on"
            " your statement alone. Correlations with little signal look like this, and files whose b is not the first lag"
        )
    elif shown != stated:
        step.say(mismatch(stated, shown))
    elif not m["cancel"]:
        step.say("the data agree with correlations.convention: %s" % stated)
    step.number("convention stated / shown by the data", "%s / %s" % (stated, shown or "undecided"))
    return shown


def mismatch(stated, shown):
    return (
        "WARNING: correlations.convention is %s but the data look like %s (2_cc/data/phase_convention.csv). If that is"
        " so every phase velocity is wrong: a quarter period is 12 %% at 2 wavelengths and 5 %% at 5, half a period twice"
        " that. Check how the files were made, correct correlations.convention and run `swant cc` again"
        % (stated, shown)
    )


def run(cfg):
    C.check_correlations(cfg)
    c, e, love = cfg["cc"], cfg["correlations"], cfg["data"]["wave"] == "love"
    table = stations.read_table(cfg["data"]["station_file"])
    names, excluded = sorted(table), stations.excluded(cfg, table)
    with Step(cfg, "2_cc", ["data", "correlations", "cc", "cores"]) as step:
        resources.limit_threads(resources.cores(cfg["cores"])[0])
        step.say(
            "correlations read from files, stated to be %s; positive lags %s" % (e["convention"], e["positive_lag"])
        )
        folders = [folder for folder in (e["folder"], e["folder_rr"]) if folder]
        files = {f: input_lists.signature(f) for folder in folders for f in input_lists.find_files(folder)}
        fs, one_sided, found = load(cfg, e["folder"], names, table, step.say, excluded)
        rr = None
        if e["folder_rr"]:
            fs_rr, sided_rr, rr = load(cfg, e["folder_rr"], names, table, step.say, excluded)
            both = {p for p in found if p in rr and rr[p][0].size == found[p][0].size}
            if (fs_rr, sided_rr) != (fs, one_sided) or not both:
                raise DataError(
                    "correlations.folder_rr: not the sampling, the lags and the pairs of correlations.folder"
                )
            step.say("  %d pairs with TT and RR; %d with one of them left out" % (len(both), len(set(found) ^ set(rr))))
            found = {p: found[p] for p in both}
        elif love:
            step.say("no RR correlations: swant disp needs a reference curve or model (disp.reference)")
        pairs = sorted(found)
        iu, ju = np.array(pairs).T
        xy = [np.array([table[names[k]][x] for k in idx]) for idx in (iu, ju) for x in ("lon", "lat")]
        dist, az = (np.atleast_1d(v) for v in geo.geodesic_km(*xy))
        near = dist <= (np.inf if c["max_distance_km"] is None else float(c["max_distance_km"]))
        pairs, iu, ju, dist, az = [p for p, k in zip(pairs, near) if k], iu[near], ju[near], dist[near], az[near]
        if not pairs:
            raise C.ConfigError("cc.max_distance_km %g km leaves no pair" % float(c["max_distance_km"]))
        used = {sources[p][1] for sources in (found, rr) if sources is not None for p in pairs}
        input_lists.write(step.path(input_lists.NAME), files, used)
        ccf = np.stack([found[p][0] for p in pairs])
        rr = None if rr is None else np.stack([rr[p][0] for p in pairs])
        count = np.any(ccf != 0, axis=1).astype(np.int64)
        attrs = dict(fs=fs, fmin=float(c["fmin_hz"]), fmax=float(c["fmax_hz"]), maxlag=(ccf.shape[1] // 2) / fs)
        if attrs["fmax"] > 0.5 * fs:
            raise C.ConfigError("cc.fmax_hz %g Hz is above half the sampling rate %g Hz" % (attrs["fmax"], fs))
        attrs.update(convention=e["convention"], one_sided=one_sided)
        filed = np.stack([found[p][2] for p in pairs])
        attrs["data_convention"] = check_convention(cfg, step, filed, dist, attrs)
        used = {names[k]: table[names[k]] for k in np.unique(np.r_[iu, ju])}
        stations.write_csv(step.path("stations_used.csv"), used)
        stack.write(cfg, step, ccf, rr, count, None, stack.pair_table(names, table, iu, ju, dist, az), [], attrs)
        step.say("station-day similarity skipped: correlations read from files have no daily sub-stacks")
        step.say("no sub-stacks: swant disp gives no jackknife errors and leaves out disp.max_jackknife_rel")
        if one_sided:
            step.say(
                "one-sided files: noise_direction.png cannot tell a direction from the opposite one, and swant disp cannot "
                "compare the two lag sides"
            )
        step.number("stations", len(used))
        step.number("pairs", len(pairs))
        step.number("pairs with data", int(count.sum()))
        step.draw()
