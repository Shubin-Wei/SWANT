"""Step 1 (swant clean): the raw records cut into UTC days and cleaned station by station, one file per day.

The records of the station table are found (swant.records: index and matching), and every station-day is read and
cleaned (swant.waveforms.read_day): the samples of the UTC day 00:00-24:00, gaps kept as gaps, median removed,
anti-alias low-pass and decimation to clean.fs_hz, instrument response removed when data.response is given.
Nothing is discarded here for its amplitude: swant cc leaves out the segments with gaps or large amplitudes.

Results in OUTPUT/1_clean/data (the figures in OUTPUT/1_clean/figures):
  record_index.csv     every raw record found (headers)
  input_files.csv      every raw file with its size and modification time, and whether it was used (swant.input_lists)
  stations_used.csv    stations with records: coordinates, channel used, hours of cleaned data (and start, end: the
                       station's time at its place, when the table gives it).  With data.wave: love, the azimuths of the
                       two channels (more than one where they change) and where they come from
  availability.csv     hours of cleaned data per station (rows) and day (columns)
  days/YYYY-MM-DD.h5   data [station, sample] float32 at fs, NaN where there is no valid sample; stations (names);
                       attributes t0 (UTC timestamp of 00:00), fs, response, prefilter_hz, made (when written).
                       With data.wave: love, data [station, 2, sample], ground motion to the north and to the east
                       (swant.horizontals), both NaN where either channel has no valid sample.
                       A day written with the same settings and response files from the same raw files, read for
                       the same stations and channels, is reused.
  psd/, spectra.csv    power spectral density of the records (swant.psd)
  station_noise.csv    hours, median noise level and daily scatter by station
"""

import hashlib
import json
import os
import time
from collections import defaultdict
from concurrent import futures
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from itertools import islice
from multiprocessing import RawArray
from uuid import uuid4

import h5py
import numpy as np

from . import config as C
from . import horizontals, init, input_lists, psd, resources, stations, waveforms
from . import records as R
from .step import Step, files_sha1

DAY_FORMAT = 6  # the cleaned days of an older SWANT are cleaned again (6: decimated in two stages, the response removed between them)
SETTINGS = ("fs", "response", "prefilter_hz", "response_sha1", "format")


def save_day(path, names, data, ok, attrs):
    """One cleaned day: data [station, sample] or [station, 2, sample] with NaN where ok [station, sample] is False;
    hours [station] of valid data."""
    with h5py.File(path + ".tmp", "w") as h:
        target = h.create_dataset("data", data.shape, np.float32)
        for i, (x, mask) in enumerate(zip(data, ok)):
            _write_station(target, i, x, mask)
        _day_metadata(h, names, ok.sum(axis=1) / float(attrs["fs"]) / 3600.0, attrs)
    os.replace(path + ".tmp", path)


def _write_station(target, row, data, ok):
    target[row] = np.where(ok, data, np.nan).astype(np.float32, copy=False)


def _day_metadata(h, names, hours, attrs):
    h["stations"] = np.array(names, "S")
    h["hours"] = np.asarray(hours, np.float64)
    h.attrs.update(attrs)
    h.attrs["made"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    h.attrs["revision"] = uuid4().hex  # distinguish days rewritten within the same second in swant cc


def load_day(path, names=None):
    """-> (names, data [station, sample] (or [station, 2, sample]) float32 with 0 in gaps, valid mask [station,
    sample], attrs); names: only these stations.

    The stations come in alphabetical order whatever their order in the file (swant cc numbers the pairs of the
    sorted names; a file assembled by hand need not be sorted)."""
    with h5py.File(path, "r") as h:
        have = [s.decode() for s in h["stations"][:]]
        wanted = None if names is None else set(names)
        rows = [k for k, s in enumerate(have) if wanted is None or s in wanted]
        x = h["data"][rows] if rows else np.zeros((0, *h["data"].shape[1:]), np.float32)
        attrs = dict(h.attrs)
    order = np.argsort([have[k] for k in rows], kind="stable")
    x = x[order]
    ok = np.isfinite(x)
    x[~ok] = 0.0
    return [have[rows[i]] for i in order], x, ok if ok.ndim == 2 else ok.all(axis=1), attrs


def _sources(recs, names, t0, fs, band=None):
    """Fingerprint of what a day is read from: per station, the channel and every raw file read (path, size,
    modification time, SAC cmpinc), with those just outside the day that the low-pass reads, and the station's time
    at its place when the table gives one.  A change of any of them cleans the day again."""
    rows = []
    for s in names:
        extra = waveforms.read_margin(recs[s][0]["fs"], fs, band)[2]
        rows += sorted(
            (s, r["network"], r["station"], r["location"], r["channel"], r["fs"], r["file"], r["size"], r["mtime"])
            + (r["cmpinc"], r.get("on"), r.get("off"))
            + ((r["cmpaz"],) if "second" in G else ())
            for r in recs[s] + G.get("second", {}).get(s, [])
            if r["end"] > t0 - extra and r["start"] < t0 + R.DAY + extra
        )
    return hashlib.sha1(repr(rows).encode()).hexdigest()


def _reusable(path, opt, src):
    if not os.path.exists(path):
        return False
    try:
        with h5py.File(path, "r") as h:
            same = all(k in h.attrs and np.array_equal(h.attrs[k], opt[k]) for k in SETTINGS)
            return same and h.attrs.get("sources") == src
    except OSError:
        return False


def _read(s, t0, fs, band, reasons):
    """One cleaned station-day -> (data [sample], or north and east [2, sample], valid mask), or (None, None)."""
    inv = G.get("inv")
    cache = G.get("response_cache")
    a, ok = waveforms.read_day(G["records"][s], t0, fs, inv, band, reasons, cache)
    if "second" not in G or a is None:
        return a, ok
    rows = G["records"][s], G["second"][s]
    b, ok_b = waveforms.read_day(rows[1], t0, fs, inv, band, reasons, cache)
    if b is None:
        return None, None
    az_a, az_b = (horizontals.azimuths(r, inv, t0, a.size, fs) for r in rows)
    ok &= ok_b & np.isfinite(az_a + az_b)
    if not ok.any():
        reasons.add("no time with both horizontal channels")
        return None, None
    x = np.zeros((2, a.size), np.float32)
    x[:, ok] = horizontals.north_east(a[ok], b[ok], az_a[ok], az_b[ok])
    return x, ok


PROGRESS_S = 60  # a progress line at least this often (s)
G = {}  # per worker process (set by _init)


def _init(shared, threads, active, day_workers):
    G.update(shared)
    G["threads"] = threads
    G["active"] = active  # 0 pending, PID reading, -1 read, -2 reused; one writer per entry
    G["day_workers"] = day_workers
    cache_bytes = shared.get("response_cache_bytes", 0)
    G["response_cache"] = waveforms.ResponseCache(cache_bytes) if cache_bytes else None
    resources.limit_threads(1)


def _one_day(t0):
    """Clean a day, or reuse it, and write its power spectral density."""
    name, message, hours, rejected = _clean_day(t0)
    if hours and psd.intervals(G["opt"]["fs"]).size:
        out = os.path.join(G["out_dir"], "..", "psd", name + ".h5")
        psd.write_day(os.path.join(G["out_dir"], name + ".h5"), out, G["threads"])
    return name, message, hours, rejected


def _clean_day(t0):
    opt, recs = G["opt"], G["records"]
    G["day_workers"][G["day_index"][t0]] = os.getpid()
    name = R.day_name(t0)
    path = os.path.join(G["out_dir"], name + ".h5")
    want = sorted(s for s, rows in recs.items() if any(r["end"] > t0 and r["start"] < t0 + R.DAY for r in rows))
    band = tuple(opt["prefilter_hz"]) or None
    src = _sources(recs, want, t0, opt["fs"], band)
    if _reusable(path, opt, src):
        with h5py.File(path, "r") as h:
            names = [s.decode() for s in h["stations"][:]]
            hours = dict(zip(names, h["hours"][:].tolist()))
            rejected = json.loads(h.attrs.get("rejected", "{}"))
        # Older days with missing stations need to be read again to establish the reasons.
        if set(want) == set(hours) | set(rejected):
            for s in want:
                G["active"][G["station_day_index"][t0, s]] = -2
            return name, "reused (same settings and raw files)", hours, rejected
    start = time.time()
    nout = int(round(R.DAY * opt["fs"]))
    shape = (2, nout) if "second" in G else (nout,)
    hours, failed, rejected = {}, [], {}

    def read(s):
        i = G["station_day_index"][t0, s]
        G["active"][i] = os.getpid()
        try:
            reasons = set()
            return s, _read(s, t0, opt["fs"], band, reasons), reasons
        except Exception as exc:
            return s, exc, set()
        finally:
            G["active"][i] = -1

    temporary, compact = path + ".tmp", path + ".compact.tmp"
    try:
        with h5py.File(temporary, "w") as h:
            target = h.create_dataset("data", (len(want), *shape), np.float32)
            with ThreadPoolExecutor(G["threads"]) as ex:
                # Reserve rows in station order, so a slow reader cannot hold
                # up the others. Keep at most one result per reader in memory.
                todo = iter(enumerate(want))
                pending = {ex.submit(read, s): row for row, s in islice(todo, G["threads"])}
                while pending:
                    done, _ = futures.wait(pending, return_when=FIRST_COMPLETED)
                    while done:
                        future = done.pop()
                        row = pending.pop(future)
                        s, got, reasons = future.result()
                        if isinstance(got, Exception):
                            failed.append("%s: %s" % (s, got))
                        elif got[0] is not None and got[1].any():
                            x, ok = got
                            _write_station(target, row, x, ok)
                            hours[s] = float(ok.sum()) / opt["fs"] / 3600
                            del x, ok
                        else:
                            rejected[s] = sorted(reasons)
                        del future, got
                        next_station = next(todo, None)
                        if next_station is not None:
                            row, s = next_station
                            pending[ex.submit(read, s)] = row
            if failed:  # the user decides (exclude the station or fix the file)
                raise R.DataError("%s: could not read %s" % (name, "; ".join(sorted(failed))))
            hours = {s: hours[s] for s in want if s in hours}
            rejected = {s: rejected[s] for s in want if s in rejected}
            if hours:
                attrs = dict(opt, t0=t0, sources=src, rejected=json.dumps(rejected))
                if len(hours) == len(want):
                    _day_metadata(h, list(hours), list(hours.values()), attrs)
        if not hours:
            if os.path.exists(path):
                os.remove(path)
            return name, "no valid data: no file", {}, rejected
        if len(hours) != len(want):
            # Contiguous HDF5 datasets cannot be resized. Only days with a
            # rejected station need a second file, copied one station at a time.
            with h5py.File(temporary, "r") as src_file, h5py.File(compact, "w") as h:
                target = h.create_dataset("data", (len(hours), *shape), np.float32)
                rows = (i for i, s in enumerate(want) if s in hours)
                for i, row in enumerate(rows):
                    target[i] = src_file["data"][row]
                _day_metadata(h, list(hours), list(hours.values()), attrs)
            os.replace(compact, path)
        else:
            os.replace(temporary, path)
    finally:
        for f in (temporary, compact):
            if os.path.exists(f):
                os.remove(f)
    return name, "%d stations, %.0f s" % (len(hours), time.time() - start), hours, rejected


def _parallelism(n_days, n_stations, n_cores, raw_fs, fs, band, love):
    """Use the most station readers within the memory budget; prefer more
    independent day processes when the same number of readers fits."""
    nout = R.DAY * fs
    extra = waveforms.read_margin(raw_fs, fs, band)[2]
    reader_bytes = waveforms.read_bytes(raw_fs, fs, bool(band)) * (1 + 2 * extra / R.DAY)
    if love:
        # One component is held while reading the other, and both are
        # rotated with float64 angle arrays, masked copies, trigonometric
        # intermediates and the two-component result at the cleaned rate.
        reader_bytes = max(reader_bytes + 5 * nout, 128 * nout)
    worker_bytes = 256 * 2**20  # Python, ObsPy, HDF5 and the inventory in each process
    max_cache = min(waveforms.RESPONSE_CACHE_BYTES, int(reader_bytes)) if band else 0
    available = resources.available_memory()
    budget = available * resources.MEMORY_FRACTION if available else float("inf")
    max_days = resources.parallel(n_days, n_cores, worker_bytes + reader_bytes)
    if available:
        max_days = min(max_days, max(1, int(budget // (worker_bytes + reader_bytes))))
    best_days, best_threads, best_cache = 0, 0, 0
    for days in range(max_days, 0, -1):
        threads = min(n_stations, n_cores // days)
        cache_bytes = max_cache
        if available:
            cache_bytes = min(cache_bytes, max(0, int(budget / days - worker_bytes - reader_bytes)))
            threads = min(threads, max(1, int((budget / days - worker_bytes - cache_bytes) // reader_bytes)))
        if (days * threads, days) > (best_days * best_threads, best_days):
            best_days, best_threads, best_cache = days, threads, cache_bytes
    return best_days, best_threads, worker_bytes + best_cache + best_threads * reader_bytes, best_cache


def _utc(t):
    import obspy

    return obspy.UTCDateTime(t).strftime("%Y-%m-%dT%H:%M:%S") if np.isfinite(t) else ""


def settings(cfg):
    c = cfg["clean"]
    resp = cfg["data"]["response"]
    pre = [float(cfg["cc"]["fmin_hz"]), float(cfg["cc"]["fmax_hz"])] if resp else []
    digest = (
        files_sha1(waveforms.response_files(resp)) if resp else ""
    )  # an edited response file cleans every day again
    return dict(
        fs=float(c["fs_hz"]), response=resp or "none", prefilter_hz=pre, response_sha1=digest, format=DAY_FORMAT
    )


def write_spectra(cfg, step, parts):
    """spectra.csv: the day with most hours of the station with the middle noise level; no file when no hour of it is
    without gaps.  parts: its records by station, for each component."""
    level, best = psd.levels(step.path("psd"), psd.band(cfg))
    if not level:
        return
    name = psd.middle(level)
    day = best[name]
    t0 = float(np.datetime64(day).astype("datetime64[s]").astype(np.int64))
    raw = np.array([waveforms.read_raw(part[name], t0) for part in parts])
    _, x, ok, attrs = load_day(step.path("days", day + ".h5"), [name])
    clean = np.where(ok[0], x[0], np.nan)
    psd.write_spectra(step.path("spectra.csv"), name, day, raw, parts[0][name][0]["fs"], clean, float(attrs["fs"]))


def _write_availability(path, hours, names, day_names):
    with open(path, "w") as fh:
        fh.write(",".join(["station"] + day_names) + "\n")
        for s in names:
            fh.write(",".join([s] + ["%.2f" % hours[d].get(s, 0.0) for d in day_names]) + "\n")


def _report_unused(step, name, reason, days):
    dates = ", ".join(R.day_name(t) for t in days) or "none"
    step.say("  %s: not used - %s (UTC dates: %s)" % (name, reason, dates))


def run(cfg):
    C.check_clean(cfg)
    love = cfg["data"]["wave"] == "love"
    channel = tuple(cfg["data"]["horizontal_channels"]) if love else cfg["data"]["channel"]
    with Step(cfg, "1_clean", ["data", "clean", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        table = stations.read_table(cfg["data"]["station_file"])
        step.say("station table: %d stations" % len(table))
        rows, bad = R.build_index(
            cfg["data"]["raw_dir"],
            step.path("record_index.csv"),
            n_cores,
            step.say,
            table=table,
            others=R.neighbour_indexes(cfg["output_dir"]),
        )
        if len(bad) <= 5:
            for f, why in bad:
                step.say("  not a seismic record (skipped): %s (%s)" % (f, why))
        else:
            step.say(
                "  %d files skipped (not seismic records): %s ..."
                % (len(bad), ", ".join(os.path.basename(f) for f, _ in bad[:5]))
            )
        exclude = stations.excluded(cfg, table)
        if love:
            recs, second, notes, unmatched = horizontals.match(rows, table, channel, exclude)
        else:
            recs, notes, unmatched = R.match(rows, table, channel, exclude)
        for n in notes:
            step.say("  " + n)
        for name, (reason, indexed) in sorted(unmatched.items()):
            _report_unused(step, name, reason, R.days({name: indexed}))
        if len(recs) < 2:
            what = " and ".join(channel) if love else channel
            raise R.DataError(
                "fewer than two stations of the table have %s records (channels of the records: %s)"
                % (what, R.channels(rows))
            )
        days = R.days(recs, cfg["data"]["start_date"], cfg["data"]["end_date"])
        names = sorted(recs)
        station_days = [
            (t, s) for t in days for s in names if any(r["end"] > t and r["start"] < t + R.DAY for r in recs[s])
        ]
        attempted = defaultdict(list)
        for t, s in station_days:
            attempted[s].append(t)
        for s in names:
            if s not in attempted:
                _report_unused(step, s, "all matching records outside selected dates", R.days({s: recs[s]}))
        if not days:
            raise R.DataError("no UTC day with records within data.start_date / end_date")
        step.say("%d stations, %d days (%s to %s)" % (len(names), len(days), R.day_name(days[0]), R.day_name(days[-1])))
        opt = settings(cfg)
        inv = waveforms.load_responses(cfg["data"]["response"]) if cfg["data"]["response"] else None
        fs = opt["fs"]
        span = int(days[0] // R.DAY), int(days[-1] // R.DAY)
        selected = init.within(recs, *span)
        parts = [selected, init.within(second, *span)] if love else [selected]
        input_lists.write(
            step.path(input_lists.NAME),
            R.indexed_files(step.path("record_index.csv")),
            {r["file"] for part in parts for rs in part.values() for r in rs},
        )
        step.say(
            "selected dates (record headers): cleaned days about %.3g GB (%d station-days at %g Hz)"
            % (len(station_days) * R.DAY * fs * 4 * (1 + love) / 1e9, len(station_days), fs)
        )
        common, per_day = init.common_hours(selected, sorted(selected))
        overlap = init.overlap_hours(common)
        sub = cfg["cc"]["substack_hours"]
        step.say(
            "  %g h sub-stacks: estimated %d / %d overlapping pairs with fewer than 3 groups"
            % (sub, (overlap < 3 * sub).sum(), len(overlap))
        )
        lag = cfg["cc"]["maxlag_s"]
        if lag is not None and sub in init.SUBSTACKS:
            _, gb = init.substack_estimate(overlap, per_day, sub, (1 + love) * (2 * int(round(lag * fs)) + 1))
            step.say("  estimated size of 2_cc/data/days: %.3g GB" % gb)
        if inv is not None:
            if not waveforms.has_responses(inv):
                opt["prefilter_hz"] = []
            waveforms.check_responses([r for part in parts for rs in part.values() for r in rs], inv)
        if love:
            unknown = horizontals.without_azimuth(recs, second, inv)
            if unknown:
                raise R.DataError(
                    "the direction of these horizontal channels is not known: %s. Give it as the channel azimuth of a "
                    "StationXML file (data.response) or as cmpaz in the SAC headers; only codes ending in N and E "
                    "tell it by themselves" % ", ".join(unknown)
                )
            oriented, lines = horizontals.orientation(selected, init.within(second, *span), inv)
            for line in lines:
                step.say(line)
        off = [
            "%s (%g Hz)" % (s, recs[s][0]["fs"])
            for s in names
            if waveforms.decimation(recs[s][0]["fs"], opt["fs"]) is None
        ]
        if off:
            raise R.DataError(
                "sampling rates not a whole multiple of clean.fs_hz = %g Hz (swant clean only decimates): %s; set a "
                "clean.fs_hz that divides every rate, or leave these stations out (data.exclude_stations)"
                % (opt["fs"], ", ".join(off))
            )
        step.say(
            "instrument responses: %s"
            % (
                "removed (%s), pre-filter flat over cc.fmin_hz-cc.fmax_hz %s Hz"
                % (cfg["data"]["response"], opt["prefilter_hz"])
                if opt["prefilter_hz"]
                else "not removed (%s: the same instrument is assumed everywhere)"
                % (
                    "%s has none, only the directions of the channels" % cfg["data"]["response"]
                    if inv
                    else "data.response is empty"
                )
            )
        )
        raw_fs = max(r[0]["fs"] for r in recs.values())
        nproc, threads, day_bytes, cache_bytes = _parallelism(
            len(days), len(names), n_cores, raw_fs, opt["fs"], opt["prefilter_hz"] or None, love
        )
        step.say(
            "days in parallel: %d, stations read at once in each: %d (about %.1f GB per day)"
            % (nproc, threads, day_bytes / 1e9)
        )
        if cache_bytes:
            step.say("  response cache: up to %.2f GB per day process" % (cache_bytes / 1e9))
        out_dir = step.path("days")
        os.makedirs(out_dir, exist_ok=True)
        shared = dict(
            opt=opt,
            records=recs,
            out_dir=out_dir,
            inv=inv,
            response_cache_bytes=cache_bytes,
            station_day_index={sd: i for i, sd in enumerate(station_days)},
            day_index={t: i for i, t in enumerate(days)},
        )
        if love:
            shared["second"] = second
            step.say("horizontal channels turned to north and east by their azimuths")
        hours = {}
        rejected = defaultdict(set)
        total_sd = len(station_days)
        # A dead worker must never leave a shared lock held.
        active = RawArray("i", total_sd)
        day_workers = RawArray("i", len(days))

        def describe(pid):
            reading = ["%s %s" % (R.day_name(t), s) for (t, s), worker in zip(station_days, active) if worker == pid]
            if reading:
                return "processing " + ", ".join(reading)
            dates = [R.day_name(t) for t, worker in zip(days, day_workers) if worker == pid]
            return "UTC day " + dates[-1] if dates else "before reading a day"

        last_done = 0
        start = last = time.monotonic()
        with resources.processes(
            nproc, initializer=_init, initargs=(shared, threads, active, day_workers), describe=describe
        ) as ex:
            pending = {ex.submit(_one_day, t) for t in days}
            while pending:
                finished, pending = wait(
                    pending, timeout=max(0, PROGRESS_S - (time.monotonic() - last)), return_when=FIRST_COMPLETED
                )
                now = time.monotonic()
                if not finished or now - last >= PROGRESS_S or not pending:
                    snapshot = active[:]
                    count, reused = snapshot.count(-1), snapshot.count(-2)
                    stalled = snapshot if count + reused == last_done else None
                    elapsed = now - start
                    remaining = resources.remaining_time(elapsed, count, total_sd - reused)
                    step.say(
                        "  station-days read: %d / %d, elapsed %.1f s, estimated remaining %s, %d reused"
                        % (count, total_sd - reused, elapsed, remaining, reused)
                    )
                    last = now
                    if stalled is not None:
                        reading = [
                            "%s %s" % (R.day_name(t), s) for (t, s), busy in zip(station_days, stalled) if busy > 0
                        ]
                        step.say(
                            "  currently reading station-days: "
                            + (", ".join(reading) or "none (preparing or writing days)")
                        )
                    last_done = count + reused
                for f in finished:
                    day, msg, h, why = f.result()
                    hours[day] = h
                    for s, reasons in why.items():
                        rejected[s].update(reasons)
                    step.say("  day %s: %s   [%d/%d days]" % (day, msg, len(hours), len(days)))
        keep = {R.day_name(t) + ".h5" for t in days if hours[R.day_name(t)]}
        for f in sorted(set(os.listdir(out_dir)) - keep):  # days outside the present selection
            os.remove(os.path.join(out_dir, f))
            step.say("  removed %s (not a day of this run)" % f)
        folder = step.path("psd")
        if not psd.intervals(fs).size:
            keep = set()
        for f in set(os.listdir(folder)) - keep if os.path.isdir(folder) else ():
            os.remove(step.path("psd", f))
        if os.path.exists(step.path("spectra.csv")):
            os.remove(step.path("spectra.csv"))
        day_names = [R.day_name(t) for t in days if hours[R.day_name(t)]]
        total = {s: sum(hours[d].get(s, 0.0) for d in day_names) for s in names}
        used = [s for s in names if total[s] > 0]
        for s in names:
            if total[s] == 0 and s in attempted:
                _report_unused(step, s, ", ".join(sorted(rejected[s])), attempted[s])
        extra = {
            s: dict(
                hours=round(total[s], 1),
                channel="%s.%s %g Hz"
                % (
                    recs[s][0]["location"],
                    "+".join(r[s][0]["channel"] for r in ((recs, second) if love else (recs,))),
                    recs[s][0]["fs"],
                ),
            )
            for s in used
        }
        for s in used:  # the station's time at its place, when the table gives one (swant.stations: moved)
            if "on" in recs[s][0]:
                extra[s].update(start=_utc(recs[s][0]["on"]), end=_utc(recs[s][0]["off"]))
        if love:
            for s in used:
                extra[s].update(oriented[s])
        stations.write_csv(step.path("stations_used.csv"), {s: table[s] for s in used}, extra)
        _write_availability(step.path("availability.csv"), hours, used, day_names)
        if used and os.path.isdir(folder):
            write_spectra(cfg, step, (recs, second) if love else (recs,))
        psd.write_station_summary(step.path("station_noise.csv"), folder, psd.band(cfg), total, step.say)
        step.number("stations with data", len(used))
        step.number("days", len(day_names))
        step.number("hours of data (all stations)", round(sum(total.values()), 1))
        step.number("median hours per station", round(float(np.median([total[s] for s in used])), 1) if used else 0)
        step.draw()
