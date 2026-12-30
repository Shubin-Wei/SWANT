"""swant export-sac: correlations as SAC files, for other programs (e.g. EGFAnalysisTimeFreq).

One file per pair, STA1_STA2.sac, two-sided (b = -L / fs, L = round(maxlag fs) the samples of lags kept), with the
SAC headers of a correlation: the first station as the "event" (evlo, evla, kevnm) and the second as the station
(stlo, stla, kstnm), dist (km), az, and user0 = number of segments stacked.
For Love waves the transverse-transverse correlation (kcmpnm TT).  Positive lags: energy travelling from station 1 to station 2.
With --daily, one file per sub-stack in each pair's folder, with the UTC start of the sub-stack as SAC reference time.
"""

import json
import os
from pathlib import Path

import h5py
import numpy as np

from .spectral_lines import apply_notches
from .step import StepError, chain, need, other_versions


def _sac(h, q, data, count, s1, s2, fs, start=None):
    import obspy
    from obspy.io.sac import SACTrace

    tr = obspy.Trace(np.asarray(data, np.float32))
    tr.stats.delta = 1.0 / fs
    if start is not None:
        tr.stats.starttime = start
    sac = SACTrace.from_obspy_trace(tr)
    sac.b = -(h["ccf"].shape[1] // 2) / fs
    sac.evlo, sac.evla = float(h["lon1"][q]), float(h["lat1"][q])
    sac.stlo, sac.stla = float(h["lon2"][q]), float(h["lat2"][q])
    sac.kevnm, sac.kstnm = s1[q][-16:], s2[q].split(".")[-1][-8:]
    sac.dist, sac.az = float(h["dist_km"][q]), float(h["az_deg"][q])
    sac.user0 = float(count)
    sac.lcalda = False
    if h.attrs.get("wave") == "love":
        sac.kcmpnm = "TT"
    return sac


def _daily(h, stack, out_dir, selected, s1, s2, fs, min_count):
    from obspy import UTCDateTime

    if "days" not in h or not h["days"].size:
        raise StepError("no daily sub-stacks: correlations read from external files do not have daily results")
    files = [Path(stack).parent / "days" / d for d in h["days"][:].astype(str)]
    if any(not f.is_file() for f in files):
        raise StepError("daily sub-stacks are missing: run `swant cc` again")
    n = 0
    for f in files:
        with h5py.File(f, "r") as day:
            n += np.count_nonzero((day["count"][:] >= max(1, min_count)) & selected[day["pair"][:]])
    print("%d SAC files (about %.2f MB) to write" % (n, n * (632 + 4 * h["ccf"].shape[1]) / 1e6))
    notches = json.loads(h.attrs.get("notches_hz", "[]"))
    for f in files:
        with h5py.File(f, "r") as day:
            pairs, counts = day["pair"][:], day["count"][:]
            for s, k in zip(*np.where((counts >= max(1, min_count)) & selected[pairs])):
                q = pairs[k]
                start = UTCDateTime(f.stem) + s * int(day.attrs["substack_hours"]) * 3600
                data = apply_notches(day["ccf"][s, k], fs, notches)
                sac = _sac(h, q, data, counts[s, k], s1, s2, fs, start)
                folder = Path(out_dir) / ("%s_%s" % (s1[q], s2[q]))
                folder.mkdir(parents=True, exist_ok=True)
                sac.write(str(folder / (start.strftime("%Y-%m-%dT%H%M%S") + ".sac")))
    return n


def run(cfg, out_dir, min_count=1, daily=False, stations=None):
    stack = need(cfg, "2_cc", "stack.h5")
    if any(Path(out_dir).glob("*.sac")) or (daily and any(Path(out_dir).glob("*/*.sac"))):
        # the pairs of an earlier export that this one leaves out would stay beside its files
        raise FileExistsError("%s holds SAC files already: give a new folder" % out_dir)
    os.makedirs(out_dir, exist_ok=True)
    if note := other_versions(cfg, chain(cfg, "2_cc")):
        print(note)
    n = 0
    with h5py.File(stack, "r") as h:
        fs = float(h.attrs["fs"])
        cnt = h["count"][:]
        s1, s2 = [x.decode() for x in h["sta1"][:]], [x.decode() for x in h["sta2"][:]]
        if unknown := sorted(set(stations or ()) - {*s1, *s2}):
            raise StepError(
                "--stations: no correlations of %s (names as in stack.h5, e.g. %s)" % (", ".join(unknown), s1[0])
            )
        selected = np.ones(len(cnt), bool) if stations is None else np.isin(s1, stations) & np.isin(s2, stations)
        if daily:
            n = _daily(h, stack, out_dir, selected, s1, s2, fs, min_count)
        else:
            for q in np.where((cnt >= min_count) & selected)[0]:
                sac = _sac(h, q, h["ccf"][q], cnt[q], s1, s2, fs)
                sac.write(os.path.join(out_dir, "%s_%s.sac" % (s1[q], s2[q])))
                n += 1
    print("%d SAC files written to %s" % (n, out_dir))
    return n
