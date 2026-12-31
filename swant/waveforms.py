"""Waveforms of one station-day (swant clean): the instrument response, the sample grid, gaps and decimation (read_day).

A UTC day 00:00-24:00, on the exact sample grid of the raw rate; gaps stay gaps (no interpolation, no zero filling);
each file resampled onto the grid before they are merged; the median of each gap-free piece is removed; zero-phase
8th-order Butterworth low-pass at 0.8 x the new Nyquist frequency and decimation by a whole factor.  When data.response
is given, the response is removed after the low-pass and a first decimation (first_stage), as MSNoise, NoisePy and
SeisMIC do: to ground velocity, ObsPy's remove_response, pre-filter flat in the correlation band (Bensen et al. 2007
sect. 2.1).
"""

import copy
import os
import pickle
from collections import OrderedDict
from threading import Lock

import numpy as np

from .records import DAY, DataError, day_name, read_quiet


# -------------------------------------------------------------------------------------------------- the responses
def response_files(path):
    """The response file, or every file under the response folder."""
    return [path] if os.path.isfile(path) else sorted(os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs)


def load_responses(path):
    """Inventory of a response file or of every readable file of a folder (StationXML, RESP, dataless SEED ...)."""
    import obspy
    import obspy.signal.invsim  # noqa: F401  Trace.remove_response imports it: in several threads at once, a deadlock

    inv, bad = None, []
    for f in response_files(path):
        try:
            part = obspy.read_inventory(f)
        except Exception as exc:
            bad.append("%s (%s)" % (f, str(exc)[:60]))
            continue
        inv = part if inv is None else inv + part
    if inv is None:
        raise DataError(
            "data.response: no file under %s is a response file ObsPy reads: %s" % (path, "; ".join(bad[:3]))
        )
    return inv


def channel_epochs(row, inv):
    """Epochs of the channel of an index row in the response files -> [(start, end, channel)] (timestamps)."""
    sel = inv.select(network=row["network"], station=row["station"], location=row["location"], channel=row["channel"])
    return [
        (
            ch.start_date.timestamp if ch.start_date else -np.inf,
            ch.end_date.timestamp if ch.end_date else np.inf,
            ch,
        )
        for net in sel
        for sta in net
        for ch in sta
    ]


def _has_response(channel):
    r = channel.response
    return r is not None and bool(r.response_stages or r.instrument_polynomial)


def has_responses(inv):
    """False for a StationXML with the directions of the channels alone (FDSN level "channel": Response is optional)."""
    return any(_has_response(ch) for net in inv for sta in net for ch in sta)


def check_responses(rows, inv):
    """Stop where the response files do not have the channel of an index row, or its response when they have responses,
    at the start or the end of the row."""
    needed = has_responses(inv)
    epochs, bad = {}, {}
    for r in rows:
        name = "%(network)s.%(station)s.%(location)s.%(channel)s" % r
        if name not in epochs:
            epochs[name] = [(a, b) for a, b, ch in channel_epochs(r, inv) if _has_response(ch) or not needed]
        for t in (r["start"], r["end"] - 1.0 / r["fs"]):
            if not any(a <= t <= b for a, b in epochs[name]):
                bad.setdefault(name, day_name(t))
    if bad:
        raise DataError(
            "data.response has no %s for %d channels: %s%s"
            % (
                "response" if needed else "channel",
                len(bad),
                ", ".join("%s on %s" % it for it in list(bad.items())[:5]),
                " ..." if len(bad) > 5 else "",
            )
        )


def response_taper_s(band):
    """Length (s) of the cosine taper at each end of a piece before its response is removed, at most: two periods of
    the lowest pre-filter frequency, half the lower band edge (and at most 5 % of the piece)."""
    return 2.0 / (0.5 * band[0])


def middle(tr):
    """The time the response file is asked at for a piece within one epoch (response_epochs): its middle, never on
    the boundary of two epochs, where both match."""
    return tr.stats.starttime + 0.5 * (tr.stats.endtime - tr.stats.starttime)


def response_epochs(tr, inv):
    """The trace cut where the response file starts or ends an epoch of its channel, so that each piece has one
    response and one orientation -> [traces]."""
    s = tr.stats
    t0, t1 = s.starttime, s.endtime
    sel = inv.select(network=s.network, station=s.station, location=s.location, channel=s.channel)
    times = {t.timestamp for net in sel for sta in net for ch in sta for t in (ch.start_date, ch.end_date) if t}
    cuts = [type(t0)(t) for t in sorted(times) if t0.timestamp < t <= t1.timestamp]
    out, start = [], t0
    for t in cuts + [None]:  # the samples before t, then those from t on
        piece = tr.slice(start, None if t is None else t - 0.5 * s.delta, nearest_sample=False)
        if piece.stats.npts:
            out.append(piece)
        start = t
    return out


RESPONSE_CACHE_BYTES = 2 * 2**30  # total retained response spectra in a clean worker


class ResponseCache:
    """Identical response evaluations in one clean worker. The returned
    arrays are private, because ObsPy inverts the spectrum in place."""

    def __init__(self, max_bytes):
        self.max_bytes = max_bytes
        self.used_bytes = 0
        self.entries = OrderedDict()
        self.lock = Lock()

    @staticmethod
    def _key(response, args, kwargs):
        try:
            # Include the complete response state (including signed floats),
            # and all the arguments of evalresp. A miss always evaluates it.
            return pickle.dumps((response, args, kwargs), protocol=pickle.HIGHEST_PROTOCOL)
        except (pickle.PickleError, AttributeError, TypeError, ValueError):
            return None

    def evaluate(self, response, *args, **kwargs):
        key = self._key(response, args, kwargs)
        if key is not None:
            with self.lock:
                if key in self.entries:
                    self.entries.move_to_end(key)
                    return tuple(a.copy() for a in self.entries[key][0])
        # Distinct responses can be evaluated by different readers at once.
        result = response.get_evalresp_response(*args, **kwargs)
        if key is None:
            return result
        size = len(key) + sum(a.nbytes for a in result)
        if size > self.max_bytes or key != self._key(response, args, kwargs):
            return result
        with self.lock:
            if key in self.entries:  # another reader evaluated it in the meantime
                self.entries.move_to_end(key)
                return result
            while self.used_bytes + size > self.max_bytes:
                self.used_bytes -= self.entries.popitem(last=False)[1][1]
            self.entries[key] = result, size
            self.used_bytes += size
            return tuple(a.copy() for a in result)


def _invertible(response, pre_filt, channel, cache=None):
    """The response with 1 at the frequencies where it is exactly 0 and the pre-filter is 0 too: ObsPy takes the inverse
    of the response before it multiplies by the pre-filter, and inf x 0 makes every sample of the piece NaN.  A zero
    where the pre-filter passes the record has no inverse."""
    from obspy.signal.invsim import cosine_sac_taper

    out = copy.copy(response)

    def evaluate(*args, **kwargs):
        spectrum, freqs = (
            response.get_evalresp_response(*args, **kwargs)
            if cache is None
            else cache.evaluate(response, *args, **kwargs)
        )
        zero = np.flatnonzero(spectrum == 0)
        inside = zero[cosine_sac_taper(freqs[zero], pre_filt) > 0]
        if inside.size:
            raise DataError(
                "the response of %s in data.response is zero at %.6g Hz: it cannot be removed between %.4g and %.4g Hz"
                % (channel, freqs[inside[0]], pre_filt[0], pre_filt[3])
            )
        spectrum[zero] = 1
        return spectrum, freqs

    out.get_evalresp_response = evaluate
    return out


def remove_response(tr, inv, band, cache=None):
    """Response of the trace's NET.STA.LOC.CHA removed from a gap-free piece within one epoch (response_epochs), to
    ground velocity, in place (asked at the piece's time, not the day's: a station's epoch begins when it was
    installed).  Pre-filter:
    cosine edges from half the lower band edge to it and from the upper edge to 1.25 x it (flat inside the band, no
    water level)."""
    f2, f3 = band
    nyq = 0.5 * tr.stats.sampling_rate
    pf = [0.5 * f2, f2, min(f3, 0.8 * nyq), min(1.25 * f3, nyq)]
    try:
        response = inv.get_response(tr.id, middle(tr))
    except Exception as exc:
        raise DataError("data.response has no response for %s at %s" % (tr.id, middle(tr))) from exc
    tr.stats.response = _invertible(response, pf, tr.id, cache)
    frac = min(0.05, response_taper_s(band) / (tr.stats.npts * tr.stats.delta))
    tr.data = tr.data.astype(np.float64)
    tr.remove_response(output="VEL", pre_filt=pf, water_level=None, zero_mean=True, taper=True, taper_fraction=frac)
    del tr.stats.response
    return tr


# ----------------------------------------------------------------------------------------------- one station-day
# Include the merged raw traces, the output grid and temporary filter arrays.
# A full 250 Hz station-day without response removal reached 49 bytes per raw
# sample above the initial process RSS.
READ_BYTES = 56
# Additional response arrays, including the FFT workspace. A full 250 Hz
# station-day with response removal reached 179 bytes per raw sample in all.
RESPONSE_BYTES = 136


def read_bytes(raw_fs, fs, response):
    """Memory (bytes) of reading one station-day: read_day."""
    rate = raw_fs / first_stage(decimation(raw_fs, fs)) if response else 0  # of the record its response is removed from
    return DAY * (raw_fs * READ_BYTES + rate * RESPONSE_BYTES)


def _decimate(d, q, sos, pad, r0):
    """Zero-phase low-pass of one gap-free piece in blocks (memory independent of its length) and its samples
    r0, r0 + q, r0 + 2q, ..."""
    from scipy.signal import sosfiltfilt

    idx = np.arange(r0, d.size, q)
    out = np.empty(idx.size)
    block = max(q * 4096, (1 << 22) // q * q)
    for a in range(0, d.size, block):
        b = min(d.size, a + block)
        lo, hi = max(0, a - pad), min(d.size, b + pad)
        y = sosfiltfilt(sos, d[lo:hi])
        k0, k1 = int(np.searchsorted(idx, a)), int(np.searchsorted(idx, b))
        out[k0:k1] = y[idx[k0:k1] - lo]
    return out


def _median(d):
    """Of one gap-free piece (each its own: offsets change across gaps), from about 100000 of its samples."""
    return float(np.median(d[:: max(1, d.size // 100000)]))


def _first_decimation(tr, k0, q, sos, pad, t0):
    """A gap-free trace that starts at raw sample k0 of the day low-passed and decimated by q in place, on the raw
    samples 0, q, 2q ... of the day -> its first sample on that grid."""
    import obspy

    raw_fs = tr.stats.sampling_rate
    k1 = -(-k0 // q)
    tr.data = _decimate(tr.data - _median(tr.data), q, sos, pad, k1 * q - k0)
    tr.stats.sampling_rate = raw_fs / q
    tr.stats.starttime = obspy.UTCDateTime(t0 + k1 * q / raw_fs)
    return k1


def points_down(tr, cmpinc, inv):
    """A vertical sensor pointing down: a dip beyond +45, nearer to straight down than to horizontal, in the response
    file (data.response; StationXML dip is degrees down from the horizontal) when it gives one for the trace, otherwise
    SAC cmpinc 180 of the trace's file.  Reversed polarity is a vertical channel of dip +90 instead of -90, and a
    horizontal one with its azimuth turned by 180 (SEED manual, appendix A): a small dip of a horizontal channel, whose
    azimuth is used as given, reverses nothing."""
    if inv is not None:
        try:
            dip = inv.get_orientation(tr.id, middle(tr)).get("dip")
        except Exception as exc:
            raise DataError("data.response has no channel %s at %s" % (tr.id, middle(tr))) from exc
        if dip is not None:
            return dip > 45
    return cmpinc not in ("", None) and abs(abs(float(cmpinc)) - 180) < 1


def first_stage(q):
    """The factor of the decimation before the response is removed: the largest divisor of q that leaves at least twice
    clean.fs_hz.  What the low-pass leaves between the new Nyquist frequency and clean.fs_hz is then still there for the
    pre-filter to take out, and does not fold into the top of the band."""
    return max(k for k in range(1, q + 1) if q % k == 0 and (k == 1 or q >= 2 * k))


def read_margin(raw_fs, fs, band=None):
    """-> (pad, guard) raw samples of the low-pass beyond each end of a piece, and the raw data read beyond each end
    of the day (s).  The guard: max(1 s, 50 output samples), and with responses removed (band: the pre-filter band)
    at least their taper (response_taper_s), whose samples are not the recorded ground motion."""
    q = int(round(raw_fs / fs))
    pad = 200 * q
    guard_s = max(1.0, 50.0 / fs, response_taper_s(band) if band is not None else 0.0)
    guard = int(np.ceil(guard_s * raw_fs))
    return pad, guard, (pad + guard) / raw_fs + 1.0


def on_grid(tr, t0, min_npts):
    """A gap-free trace as float64 on the raw sample grid of the day starting at t0, resampled onto it (Lanczos) when
    it starts off the grid -> the trace, or None when it starts off the grid with fewer than min_npts samples.  Done
    before the traces are merged: Stream.merge puts a trace on the grid of the first one without shifting it."""
    import obspy

    tr.data = np.asarray(tr.data, np.float64)
    fs = tr.stats.sampling_rate
    grid = (tr.stats.starttime.timestamp - t0) * fs
    if abs(grid - round(grid)) <= 0.05:
        return tr
    if tr.stats.npts < min_npts:
        return None
    tr.interpolate(fs, starttime=obspy.UTCDateTime(t0 + np.ceil(grid) / fs), method="lanczos", a=20)
    return tr


def merge_on_grid(traces, t0, raw_fs, rejected=None):
    """Traces on the sample grid of the day starting at t0 -> the contiguous pieces of their samples, as Stream.merge
    method -1 then 0: an overlap of identical samples is joined, one where any sample differs becomes a gap.  Each
    trace is written once into one array of the day, so the time grows with the samples; Stream.merge copies the
    growing trace at every join, which for a day cut into some 10^5 records of a few seconds takes hours."""
    import obspy

    k = [int(round((tr.stats.starttime.timestamp - t0) * raw_fs)) for tr in traces]
    k0 = min(k)
    n = max(a + tr.stats.npts for a, tr in zip(k, traces)) - k0
    val = np.zeros(n)
    have = np.zeros(n, bool)
    bad = np.zeros(n, bool)
    for a, tr in sorted(zip(k, traces), key=lambda t: t[0]):
        s = slice(a - k0, a - k0 + tr.stats.npts)
        d = np.asarray(tr.data, np.float64)
        old = have[s]
        if old.any() and not np.array_equal(val[s][old], d[old]):
            bad[s] |= old
        val[s] = np.where(old, val[s], d)
        have[s] = True
    if rejected is not None and bad.any():
        rejected.add("conflicting overlaps")
    good = np.r_[False, have & ~bad, False]
    edges = np.flatnonzero(np.diff(good.astype(np.int8)))
    head = {key: traces[0].stats[key] for key in ("network", "station", "location", "channel")}
    return [
        obspy.Trace(
            val[a:b].copy(), dict(head, sampling_rate=raw_fs, starttime=obspy.UTCDateTime(t0 + (k0 + a) / raw_fs))
        )
        for a, b in zip(edges[::2], edges[1::2])
    ]


def read_raw(rows, t0):
    """The raw samples of one channel (rows: its index rows) in the UTC day starting at t0, NaN in gaps."""
    import obspy

    fs = rows[0]["fs"]
    out = np.full(int(round(DAY * fs)), np.nan, np.float32)
    want = tuple(rows[0][k] for k in ("network", "station", "location", "channel"))
    for path in sorted({r["file"] for r in rows if r["end"] > t0 and r["start"] < t0 + DAY}):
        for tr in read_quiet(path, starttime=obspy.UTCDateTime(t0), endtime=obspy.UTCDateTime(t0 + DAY)):
            s = tr.stats
            if (s.network, s.station, s.location, s.channel) == want and abs(s.sampling_rate - fs) < 1e-6:
                k = max(0, int(round((s.starttime.timestamp - t0) * fs)))
                d = np.asarray(tr.data[: out.size - k])
                out[k : k + d.size] = d
    t = t0 + np.arange(out.size) / fs  # the station's time at this place
    out[(t < rows[0].get("on", -np.inf)) | (t >= rows[0].get("off", np.inf))] = np.nan
    return out


def decimation(raw_fs, fs):
    """The whole factor q = raw_fs / fs, or None: swant clean only decimates."""
    q = int(round(raw_fs / fs))
    return q if q >= 1 and abs(raw_fs / fs - q) <= 1e-6 else None


def read_day(rows, t0, fs, inv=None, band=None, rejected=None, response_cache=None):
    """Records of one station for the UTC day starting at t0 -> (data at fs [86400 fs], valid mask) or (None, None).

    rows: the index rows of the station (one location / channel / rate).  A decimated sample is valid only when the
    raw data within the guard of read_margin were all present (the low-pass needs them).  Only the records within the
    station's time at its place are read (swant.stations: moved), before anything else is done with them.  A record of
    a sensor pointing down is multiplied by -1, file by file (points_down); with inv, each epoch of the response file
    uses its own orientation and, with band (the pre-filter band), its response is removed (response_epochs). Non-finite values are gaps before overlaps are merged.
    rejected, when provided, collects the reasons pieces were discarded."""
    import obspy
    from scipy.signal import butter

    rejected = set() if rejected is None else rejected
    raw_fs = rows[0]["fs"]
    q = decimation(raw_fs, fs)
    if q is None:
        raise DataError("raw sampling rate %g Hz is not a whole multiple of clean.fs_hz = %g Hz" % (raw_fs, fs))
    nout = int(round(DAY * fs))
    pad, guard, extra = read_margin(raw_fs, fs, band)
    want = (rows[0]["network"], rows[0]["station"], rows[0]["location"], rows[0]["channel"])
    on, off = rows[0].get("on", -np.inf), rows[0].get("off", np.inf)  # the station's time at this place
    r0, r1 = max(t0 - extra, on), min(t0 + DAY + extra, off)
    if r1 <= r0:
        rejected.add("all gaps")
        return None, None
    st = obspy.Stream()
    cmpinc = {r["file"]: r["cmpinc"] for r in rows}
    for path in sorted({r["file"] for r in rows if r["end"] > r0 and r["start"] < r1}):
        part = read_quiet(path, starttime=obspy.UTCDateTime(r0), endtime=obspy.UTCDateTime(r1))
        for tr in part:
            s = tr.stats
            if (s.network, s.station, s.location, s.channel) == want and abs(s.sampling_rate - raw_fs) < 1e-6:
                for p in [tr] if inv is None else response_epochs(tr, inv):
                    if points_down(p, cmpinc[path], inv):
                        p.data = -p.data  # the same type as the other records (merge)
                    parts = [p]
                    if np.issubdtype(p.data.dtype, np.floating) and not np.isfinite(p.data).all():
                        # Let finite samples from another file fill holes before testing for conflicting overlaps.
                        p.data = np.ma.masked_invalid(p.data)
                        parts = p.split()
                    for piece in parts:
                        aligned = on_grid(piece, t0, 2 * guard + 1)
                        if aligned is None:
                            rejected.add("records too short")
                        else:
                            st.append(aligned)
    sos = butter(8, 0.8 * fs / 2, btype="low", fs=raw_fs, output="sos")
    q1 = first_stage(q)
    pieces = []
    for tr in merge_on_grid(st, t0, raw_fs, rejected) if len(st) else []:
        for p in [tr] if band is None else response_epochs(tr, inv):
            if p.stats.npts <= 2 * guard + 1:
                rejected.add("records too short")
                continue
            k0 = int(round((p.stats.starttime.timestamp - t0) * raw_fs))
            if band is not None:
                k0 = _first_decimation(p, k0, q1, sos, pad, t0)
                remove_response(p, inv, band, response_cache)
            pieces.append((k0, np.asarray(p.data, np.float64)))
    if band is not None:  # from here on, the records at the rate of the first stage
        raw_fs, q = raw_fs / q1, q // q1
        pad, guard, _ = read_margin(raw_fs, fs, band)
    lo = np.ceil((on - t0) * raw_fs)  # the raw samples within the station's time at this place, [lo, hi)
    hi = np.ceil((off - t0) * raw_fs)
    cut = [(int(max(a, lo)), int(min(a + d.size, hi))) for a, d in pieces]
    if any(b1 - b0 <= 2 * guard + 1 for b0, b1 in cut):
        rejected.add("records too short")
    pieces = [(b0, d[b0 - a : b1 - a]) for (a, d), (b0, b1) in zip(pieces, cut) if b1 - b0 > 2 * guard + 1]
    pieces = [(a, d) for a, d in pieces if a + d.size > 0 and a < nout * q]
    if not pieces:
        if not rejected:
            rejected.add("all gaps")
        return None, None
    y = np.zeros(nout, np.float32)
    ok = np.zeros(nout, bool)
    for a, d in sorted(pieces, key=lambda t: t[0]):
        j0 = max(0, -(-a // q))
        j1 = min(nout, (a + d.size - 1) // q + 1)
        if j1 <= j0:
            continue
        r0 = j0 * q - a
        lo = max(0, r0 - pad - guard)
        hi = min(d.size, (j1 - 1) * q - a + 1 + pad + guard)
        x = d[lo:hi] - _median(d)
        z = _decimate(x, q, sos, pad, r0 - lo) if band is None else x[r0 - lo :: q]  # low-passed before the response
        y[j0 : j0 + min(z.size, j1 - j0)] = z[: j1 - j0]
        g0 = max(j0, -(-(a + guard) // q))
        g1 = min(j1, (a + d.size - 1 - guard) // q + 1)
        if g1 > g0:
            ok[g0:g1] = True
    if not ok.any() and not rejected:
        rejected.add("all gaps")
    return y, ok
