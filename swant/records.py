"""Raw records: the index of the files, and which records belong to which station.

Index: every file under data.raw_dir is read once with ObsPy (headers only; any format ObsPy recognises, any folder
layout).  The index is the table 1_clean/data/record_index.csv (file, network, station, location, channel, sampling
rate, start, end); a file whose size and modification time did not change is not read again, unless the stations of
the table or data.channel changed (records of other stations and channels are kept only as one span per file).  Files ObsPy cannot read are
listed in the log and skipped.

Stations: a record belongs to a station of the table when its header network and station codes are the table's
(NET.STA), or, for a table without a network column, when its station code is.  Only channels matching
data.channel (default "*Z", the vertical component) are used; a station with records on several location / channel
/ rate combinations uses the one with most data (the log lists the others).  For Love waves (data.wave) the records of
two horizontal channels are matched by swant.horizontals.  Names that do not match are reported, never guessed.  When the table gives a station's start and end (an instrument moved during the survey), only its
records within them are used, cut at those times; the log gives the hours outside.

The samples of a station-day are read by swant.waveforms.
"""

import csv
import fnmatch
import hashlib
import os
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, wait
from datetime import UTC, datetime
from itertools import islice
from threading import Lock
from time import monotonic

import numpy as np

DAY = 86400.0
READ_LOCK = Lock()  # ObsPy/libmseed installs process-global ctypes logging callbacks
INDEX_PROGRESS_S = 60  # report progress even if no header has finished during this interval


class DataError(ValueError):
    pass


# ----------------------------------------------------------------------------------------------------- the index
INDEX_COLUMNS = [
    "file", "size", "mtime", "network", "station", "location", "channel", "fs", "start", "end", "cmpinc", "context",
    "start_utc", "end_utc"
]  # fmt: skip


def find_files(raw_dir):
    if not raw_dir or not os.path.isdir(raw_dir):
        raise DataError("data.raw_dir %s is not a directory" % raw_dir)
    raw_dir = os.path.abspath(raw_dir)
    out = []
    for root, dirs, files in os.walk(raw_dir, followlinks=True):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        out += [os.path.join(root, f) for f in sorted(files) if not f.startswith(".")]
    return out


def read_quiet(path, **kw):
    """obspy.read without printing its warnings (recorder files often carry padding blocks, one warning each)."""
    import warnings

    import obspy

    # Concurrent libmseed calls can replace each other's logging callbacks and
    # call a freed callback. Keep format detection and reading in the same
    # critical section; sample processing and separate processes stay parallel.
    with READ_LOCK, warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return obspy.read(path, **kw)


def _want_codes(table):
    if not table:
        return None
    return {(s["network"], s["station"]) if s["network"] else s["station"] for s in table.values()}


def _scan_context(want_codes, channel):
    """Fingerprint of what _scan keeps in detail: the table's station codes and data.channel."""
    codes = None if want_codes is None else sorted(map(str, want_codes))
    return hashlib.sha1(repr((codes, channel)).encode()).hexdigest()[:16]


def _matches(code, channel):
    """Whether a channel code fits the pattern, or one of the patterns (the two horizontal channels)."""
    return any(fnmatch.fnmatch(code, p) for p in ([channel] if isinstance(channel, str) else channel))


def channels(rows):
    """The channel codes of the records, for a message."""
    return ", ".join(sorted({r["channel"] or "(blank)" for r in rows})) or "none"


def _scan(path, want_codes=None, channel=None):
    st = os.stat(path)
    try:
        traces = read_quiet(path, headonly=True)
    except Exception as exc:
        return path, None, "%s: %s" % (type(exc).__name__, str(exc)[:120])
    grouped = defaultdict(list)
    for tr in traces:
        s = tr.stats
        ci, az = (s.sac.get(key) if "sac" in s else None for key in ("cmpinc", "cmpaz"))
        grouped[(s.network, s.station, s.location, s.channel, float(s.sampling_rate))].append(
            (
                s.starttime.timestamp,
                s.endtime.timestamp + 1.0 / s.sampling_rate,
                *("" if v is None or v == -12345.0 else float(v) for v in (ci, az)),
            )
        )
    rows = []
    for (net, sta, loc, cha, fs), spans in grouped.items():
        wanted = want_codes is None or (net, sta) in want_codes or sta in want_codes
        ch_ok = channel is None or _matches(cha, channel)
        if not wanted or not ch_ok:
            spans = [(min(x[0] for x in spans), max(x[1] for x in spans), *spans[0][2:])]
        elif len(spans) > 50:
            by_hr = defaultdict(list)
            for span in spans:
                by_hr[int(span[0] // 3600)].append(span)
            spans = [(min(x[0] for x in v), max(x[1] for x in v), *v[0][2:]) for _, v in sorted(by_hr.items())]
        for a, b, ci, az in spans:
            rows.append(
                dict(
                    file=path,
                    size=st.st_size,
                    mtime=st.st_mtime_ns,
                    network=net,
                    station=sta,
                    location=loc,
                    channel=cha,
                    fs=fs,
                    start=a,
                    end=b,
                    cmpinc=ci,
                    cmpaz=az,
                    context=_scan_context(want_codes, channel),
                )
            )
    return path, rows, None


def build_index(raw_dir, index_csv, n_cores=1, log=print, table=None, channel=None):
    """Scan the headers (reusing index_csv for unchanged files) -> (rows, unreadable [(file, reason)])."""
    files = find_files(raw_dir)
    if not files:
        raise DataError("no files under %s" % raw_dir)
    old = defaultdict(list)
    if os.path.exists(index_csv):
        with open(index_csv, newline="") as fh:
            for r in csv.DictReader(fh):
                old[r["file"]].append(r)
    columns = INDEX_COLUMNS if channel is None or isinstance(channel, str) else INDEX_COLUMNS + ["cmpaz"]
    want = _want_codes(table)
    context = _scan_context(want, channel)
    rows, bad_rows, todo, unreadable = [], [], [], []
    for f in files:
        st = os.stat(f)
        prev = old.get(f)
        same = prev and int(prev[0]["size"]) == st.st_size and int(prev[0]["mtime"]) == st.st_mtime_ns
        if same and prev[0].get("context") == context:
            valid = [_typed(r) for r in prev if r["network"] != "" or r["station"] != ""]
            if valid:
                rows += valid
            else:
                bad_rows += prev
                unreadable.append((f, "not a seismic record (cached)"))
        else:
            todo.append(f)
    log("  %d files: %d indexed before, %d to read" % (len(files), len(files) - len(todo), len(todo)))
    if todo:
        from . import resources

        tasks = iter(todo)
        every = max(
            1, len(todo) // 10
        )  # a line per tenth of the files, at most one a second, or every INDEX_PROGRESS_S
        workers = max(1, min(n_cores, len(todo)))
        completed = reported = done_bytes = 0
        sizes = {f: os.path.getsize(f) for f in todo}
        total_bytes = sum(sizes.values())
        start = last = monotonic()
        failed = {}
        with resources.processes(workers) as ex:
            # Keep a bounded queue and collect completed files in any order. A
            # slow earlier file must not hide progress on the other files.
            pending = {ex.submit(_scan, f, want, channel) for f in islice(tasks, 8 * workers)}
            while pending:
                finished, pending = wait(
                    pending, timeout=max(0, INDEX_PROGRESS_S - (monotonic() - last)), return_when=FIRST_COMPLETED
                )
                for future in finished:
                    path, got, err = future.result()
                    done_bytes += sizes[path]
                    if got is None:
                        failed[path] = err
                        st = os.stat(path)
                        bad_rows.append(
                            dict.fromkeys(INDEX_COLUMNS, "")
                            | {"file": path, "size": st.st_size, "mtime": st.st_mtime_ns, "context": context}
                        )
                    else:
                        rows += got
                pending.update(ex.submit(_scan, f, want, channel) for f in islice(tasks, len(finished)))
                completed += len(finished)
                now = monotonic()
                tenth = completed - reported >= every and now - last >= 1
                if tenth or now - last >= INDEX_PROGRESS_S or not pending:
                    elapsed = now - start
                    remaining = resources.remaining_time(elapsed, done_bytes, total_bytes)
                    log(
                        "  headers read: %d / %d files, elapsed %.1f s, estimated remaining %s"
                        % (completed, len(todo), elapsed, remaining)
                    )
                    last, reported = now, completed
        unreadable.extend((f, failed[f]) for f in todo if f in failed)
    rows.sort(key=lambda r: (r["file"], r["start"]))
    all_rows = sorted(rows + bad_rows, key=lambda r: (r["file"], str(r["start"])))
    os.makedirs(os.path.dirname(index_csv), exist_ok=True)
    with open(index_csv + ".tmp", "w", newline="") as fh:
        w = csv.DictWriter(fh, columns)
        w.writeheader()
        for r in all_rows:
            row = {k: r.get(k, "") for k in columns}
            for k in ("start", "end"):
                if r[k] != "":
                    row[k + "_utc"] = datetime.fromtimestamp(float(r[k]), UTC).isoformat()
            w.writerow(row)
    os.replace(index_csv + ".tmp", index_csv)
    return rows, unreadable


def _typed(r):
    out = {k: v for k, v in r.items() if k not in ("start_utc", "end_utc")}
    for k in ("fs", "start", "end"):
        out[k] = float(r[k])
    out["size"], out["mtime"] = int(r["size"]), int(r["mtime"])
    for k in ("cmpinc", "cmpaz"):
        out[k] = float(r[k]) if r.get(k) not in ("", None) else ""
    return out


# ------------------------------------------------------------------------------------------------ the stations
def within_place(rows, station):
    """The rows cut to the time station["on"]..station["off"] its instrument was at its place, when it has one."""
    if "on" not in station:
        return rows
    on, off = station["on"], station["off"]
    rows = [dict(r, start=max(r["start"], on), end=min(r["end"], off), on=on, off=off) for r in rows]
    return [r for r in rows if r["end"] > r["start"]]


def match(rows, table, channel="*Z", exclude=(), what=None):
    """Records of each table station -> (records {name: [rows]}, notes [str], unused {name: (reason, its rows)}).

    The name of a station is the table's: NET.STA, or STA for a table without networks (then the header network
    must be unique for that code). what: the channels as the messages name them (channel). unused: the table stations left
    out, why, and their indexed rows (the log of swant clean)."""
    what = what or channel
    notes, unmatched = [], {}
    by_code, indexed = defaultdict(list), defaultdict(list)
    for r in rows:
        indexed[(r["network"], r["station"])].append(r)
        indexed[r["station"]].append(r)
        if fnmatch.fnmatch(r["channel"], channel):
            by_code[(r["network"], r["station"])].append(r)
    found, all_time, used_time = {}, {}, defaultdict(float)
    for name, s in table.items():
        code = (s["network"], s["station"]) if s["network"] else s["station"]
        if name in exclude:
            unmatched[name] = ("excluded by data.exclude_stations", indexed[code])
            continue
        if s["network"]:
            got = by_code.get((s["network"], s["station"]), [])
        else:
            nets = sorted({n for (n, c) in by_code if c == s["station"]})
            if len(nets) > 1:
                notes.append(
                    "%s: records of networks %s carry this station code; give the network in the table"
                    % (name, ", ".join(nets))
                )
                unmatched[name] = ("ambiguous station code (networks %s)" % ", ".join(nets), indexed[code])
                continue
            got = by_code.get((nets[0], s["station"]), []) if nets else []
        if not got:
            unmatched[name] = ("no matching %s records" % what, indexed[code])
            continue
        if "start" in s:  # the records within the station's time at this place (swant.stations: moved)
            code = "%s.%s" % (got[0]["network"], got[0]["station"])
            on, off = s["start"], s["end"]
            all_time[code] = sum(r["end"] - r["start"] for r in got)
            before = got
            got = within_place(got, dict(on=on, off=off))
            used_time[code] += sum(r["end"] - r["start"] for r in got)
            if not got:
                unmatched[name] = ("all matching records outside station table times", before)
                continue
        found[name] = _one_sensor(name, got, notes)
    outside = [
        (code, (all_time[code] - used_time[code]) / 3600)
        for code in sorted(all_time)
        if all_time[code] - used_time[code] > 3.6  # ignore < 0.001 h floating-point dust
    ]
    if outside:
        notes.append(
            "%d station%s with records outside the table times (%.1f h total, not used): %s%s"
            % (
                len(outside),
                "" if len(outside) == 1 else "s",
                sum(h for _, h in outside),
                ", ".join("%s (%.1f h)" % it for it in outside[:5]),
                " ..." if len(outside) > 5 else "",
            )
        )
    table_codes = {(s["network"], s["station"]) if s["network"] else s["station"] for s in table.values()}
    extra = sorted({"%s.%s" % k for k in by_code if k not in table_codes and k[1] not in table_codes})
    if extra:
        notes.append(
            "records of %d stations not in the table (not used): %s%s"
            % (len(extra), ", ".join(extra[:20]), " ..." if len(extra) > 20 else "")
        )
    missing = sorted(set(table) - set(found) - set(exclude))
    if missing:
        notes.append(
            "%d table stations without %s records: %s%s"
            % (len(missing), what, ", ".join(missing[:20]), " ..." if len(missing) > 20 else "")
        )
    return found, notes, unmatched


def _one_sensor(name, rows, notes):
    """One location / channel / rate per station: the one with most data."""
    dur = defaultdict(float)
    for r in rows:
        dur[(r["location"], r["channel"], r["fs"])] += r["end"] - r["start"]
    best = max(dur, key=dur.get)
    if len(dur) > 1:
        notes.append(
            "%s: used %s.%s %g Hz; also present: %s"
            % (
                name,
                best[0],
                best[1],
                best[2],
                ", ".join("%s.%s %g Hz (%.1f h)" % (k[0], k[1], k[2], v / 3600) for k, v in dur.items() if k != best),
            )
        )
    return [r for r in rows if (r["location"], r["channel"], r["fs"]) == best]


def days(records, start_date=None, end_date=None):
    """UTC days (timestamps of 00:00) that hold records, within data.start_date / end_date."""
    import obspy

    lo = obspy.UTCDateTime(str(start_date)).timestamp if start_date else -np.inf
    hi = obspy.UTCDateTime(str(end_date)).timestamp if end_date else np.inf
    out = set()
    for rows in records.values():
        for r in rows:
            t = np.floor(r["start"] / DAY) * DAY
            while t < r["end"]:
                if lo <= t <= hi:
                    out.add(t)
                t += DAY
    return sorted(out)


def day_name(t0):
    import obspy

    return obspy.UTCDateTime(t0).strftime("%Y-%m-%d")
