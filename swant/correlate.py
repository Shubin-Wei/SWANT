"""Step 2 (swant cc): cross-correlation of every station pair, day by day, and the stack.  With correlations.folder the
correlations are read from files instead: swant.read_correlations.

Input: the cleaned days of swant clean (1_clean/data/days), without the stations of data.exclude_stations and the days
outside data.start_date / end_date.  For every day:
  1. segments of cc.segment_s, overlapping by cc.overlap (Welch averaging, Seats et al. 2012); remove the linear
     trend of every gap-free segment. The median RMS of nonzero residuals over the station-day estimates the
     background standard deviation. Leave out zero residuals and segments whose absolute residual peak exceeds
     cc.max_over_std times this scale (NoisePy, Jiang & Denolle 2020). Apply a 5 % cosine taper to the retained
     residuals;
  2. spectral whitening of both records (Bensen et al. 2007), F / max(|F|, A) with A the running mean of |F| over
     a centered window of frequency bins. Where |F| is above its running mean this is the cross-coherence compared
     and recommended by Xu et al. (2021) for high-frequency dense arrays, F / |F|; weaker bins (narrow spectral
     holes, notches) are divided by
     the running mean, the smoothed-spectrum whitening of Bensen et al. (2007), and so count less instead of being
     raised to unit amplitude; kept between cc.fmin_hz and cc.fmax_hz with quarter-octave cosine edges;
  3. the segments of each sub-stack (cc.substack_hours) averaged in the frequency domain and transformed back to lags
     -maxlag..+maxlag.  Positive lag: energy travelling from station 1 to station 2 of the pair (names sorted).
The stack over the sub-stacks: cc.stack_method robust (default; a weight per sub-stack, which leaves out
a disturbed day or hour without changing the waveform, stack_days) or linear (the average of all segments, Bensen et
al. 2007).

Love waves (data.wave: love): the days hold two components, north and east, and everything done to them is common to
both, so that the ground motion keeps its polarization and may be turned to any direction afterwards (Lin et al. 2008):
a segment is used when both components pass step 1, and |F| in step 2 is sqrt(|F_N|^2 + |F_E|^2), which does not depend
on the directions of the components (Lin et al. divide both by the smoothed spectrum of the east one).  The four
correlations NN, NE, EN, EE of a sub-stack are turned to transverse-transverse (TT) and radial-radial (RR) with the
azimuths of the path at its two ends (swant.horizontals.rotation), and the robust stack weighs a sub-stack once for both.

Results in OUTPUT/2_cc/data (the figures in OUTPUT/2_cc/figures):
  days/YYYY-MM-DD.h5   sub-stacks of one day: ccf [sub-stack, pair, lag], count [sub-stack, pair] (segments),
                       pair (index into stack.h5), stations, requested (the stations asked for); a day computed
                       with the same settings, from the same cleaned day and for the same pairs is reused (its
                       pair indices rewritten for this stack.h5)
  stack.h5             ccf [pair, lag], count [pair], weights [sub-stack, pair] (robust stack), sta1, sta2,
                       lon1 lat1 lon2 lat2, dist_km (WGS84), az_deg
  spectrum.csv         median amplitude spectrum of the correlations, its running background and, with cc.notch_hz, the
                       spectrum after the notches
  spectral_lines.csv   the narrow lines found in it: suggested half width of a notch, amplitude over the background
With data.wave: love, ccf is TT and ccf_rr the same for RR, in both; attribute wave.
"""

import glob
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack

import h5py
import numpy as np
from scipy.ndimage import uniform_filter1d

from . import cc_kernel as K
from . import clean, geo, horizontals, read_correlations, resources, stack, stations
from . import config as C
from . import records as R
from .step import Step, data_dir, need

DAY_FORMAT = 5  # recompute earlier days: whitening width follows the segment's frequency spacing
WHITEN_SMOOTH_BINS = 10  # width in FFT bins, rounded up to a centered odd window (NoisePy, Seats et al. 2012)
PAIR_CHUNK = 2000  # pairs transformed back to lags at a time
STACK_CHUNK_BYTES = 2 * 2**30  # at most this much sub-stack data per buffer
STACK_OPEN_FILES = 128  # limit the number of HDF5 files kept open
SEGMENT_BLOCK = 64  # segment spectra held in memory at a time


def band_taper(freqs, b0, b1):
    """Cosine edges over a quarter octave inside each end of the band."""
    f = freqs[b0:b1]
    lo, hi = f[0], f[-1]
    t = np.ones(f.size)
    r = np.log2(f / lo) / 0.25
    t = np.where(r < 1, 0.5 * (1 - np.cos(np.pi * np.clip(r, 0, 1))), t)
    r = np.log2(hi / f) / 0.25
    t = np.where(r < 1, t * 0.5 * (1 - np.cos(np.pi * np.clip(r, 0, 1))), t)
    return t


def segment_starts(n_samples, seg, overlap):
    step = max(1, int(round(seg * (1 - overlap))))
    return np.arange(0, n_samples - seg + 1, step)


def station_windows(x, ok, starts, n, max_over_std):
    """Select windows using a robust station-day scale in the same detrended data as the peaks."""
    gapfree, peak, rms = K.segment_metrics(x, ok, starts, n)
    good = rms > 0
    if max_over_std > 0 and good.any():
        scale = np.median(rms[good])
        good &= peak <= max_over_std * scale
    return gapfree, good


def day_ccf(X, OK, iu, ju, opt, nsub, threads=1, turn=None, components=None):
    """Cross-coherence of the pairs (iu, ju) of one day.

    X [nsta, 86400 fs] float32 data, OK the valid mask.  -> (ccf [nsub, npair, 2L+1] float32, count [nsub, npair],
    used [nsta] segments used per station, gapfree [nsta] segments without a gap).
    With X [nsta, 2, 86400 fs] (north, east) and turn [2, 4, npair] (horizontals.rotation): ccf [nsub, npair,
    2 (2L+1)], the lags of TT followed by those of RR."""
    fs = opt["fs"]
    n = int(round(opt["segment"] * fs))
    L = int(round(opt["maxlag"] * fs))
    freqs = np.arange(n // 2 + 1) * fs / n
    band = np.where((freqs >= opt["fmin"]) & (freqs <= opt["fmax"]))[0]
    b0, b1 = band[0], band[-1] + 1
    taper = band_taper(freqs, b0, b1)
    nw = min(WHITEN_SMOOTH_BINS, band.size - 1) | 1  # odd width, no larger than the retained band
    win = np.ones(n)
    tl = max(1, int(0.05 * n))
    w = 0.5 * (1 - np.cos(np.pi * np.arange(tl) / tl))
    win[:tl], win[-tl:] = w, w[::-1]
    X = X[:, None] if turn is None else X  # [station, component, sample]
    ns, nc, npair = X.shape[0], X.shape[1], iu.size
    ci, cj = np.divmod(np.arange(nc * nc), nc) if components is None else np.asarray(components).T
    nout = 1 if turn is None else turn.shape[0]
    iuc, juc = ((nc * p + c[:, None]).ravel() for p, c in ((iu, ci), (ju, cj)))
    starts = segment_starts(X.shape[2], n, opt["overlap"])
    sub_len = X.shape[2] / nsub
    sub_of = np.minimum(nsub - 1, ((starts + n // 2) // sub_len).astype(int))
    ccf = np.zeros((nsub, npair, nout * (2 * L + 1)), np.float32)
    count = np.zeros((nsub, npair), np.int32)

    def quality(i):
        parts = [station_windows(x, OK[i], starts, n, opt["max_over_std"]) for x in X[i]]
        return parts[0][0], np.all([good for _, good in parts], axis=0)

    def spectra(k):
        good = accepted[k]
        if good.sum() < 2:
            return None
        s0 = starts[k]
        x = X[good, :, s0 : s0 + n].reshape(-1, n)
        F = np.fft.rfft(K.detrend_linear(x) * win, axis=1)[:, b0:b1]
        amp = np.abs(F)
        if nc > 1:  # one amplitude for the components of a station
            amp = np.repeat(np.sqrt(np.sum(amp.reshape(-1, nc, b1 - b0) ** 2, axis=1)), nc, axis=0)
        amp = np.maximum(amp, uniform_filter1d(amp, size=nw, axis=1, mode="nearest"))
        return (F / (amp + 1e-30) * taper).astype(np.complex64).reshape(-1, nc, b1 - b0)

    with ThreadPoolExecutor(threads) as pool:
        qc = list(pool.map(quality, range(ns)))
        accepted = np.stack([q[1] for q in qc], axis=1)
        used = accepted.sum(axis=0)
        gapfree = np.array([q[0].sum() for q in qc])
        for s in range(nsub):
            ks = np.flatnonzero(sub_of == s)
            if not ks.size:
                continue
            acc = None
            cnt = np.zeros(iuc.size, np.int32)
            for k0 in range(0, ks.size, SEGMENT_BLOCK):
                block = ks[k0 : k0 + SEGMENT_BLOCK]
                good = accepted[block]
                spec = np.empty((block.size, ns, nc, b1 - b0), np.complex64)
                for k, F in enumerate(pool.map(spectra, block)):
                    if F is None:
                        good[k] = False
                    else:
                        spec[k, good[k]] = F  # pair_sums reads only joint valid station windows
                if good.any():
                    if acc is None:
                        acc = np.zeros((iuc.size, b1 - b0), np.complex128)
                    spec = spec.reshape(block.size, nc * ns, b1 - b0)
                    K.pair_sums(spec, np.repeat(good, nc, axis=1), block.size, iuc, juc, acc, threads, cnt)
            cnt = cnt[:npair]  # the same for every component pair
            if not cnt.any():
                continue
            for c0 in range(0, npair, PAIR_CHUNK):
                active = c0 + np.flatnonzero(cnt[c0 : c0 + PAIR_CHUNK])
                if not active.size:
                    continue
                for c in range(nout):
                    full = np.zeros((active.size, n // 2 + 1), np.complex128)
                    full[:, b0:b1] = _component(acc, active, npair, turn, c) / cnt[active, None]
                    x = np.fft.irfft(full, n=n, axis=1)
                    lags = ccf[s, :, c * (2 * L + 1) : (c + 1) * (2 * L + 1)]
                    lags[active, :L] = x[:, -L:]
                    lags[active, L:] = x[:, : L + 1]
            count[s] = cnt
    return ccf, count, used, gapfree


def _component(acc, rows, npair, turn, c):
    """Pair sums of the pairs rows: acc itself, or its component pairs [4 npair, frequency] turned to TT (c = 0) or
    RR (c = 1)."""
    if turn is None:
        return acc[rows]
    return sum(turn[c, k, rows, None] * acc[k * npair + rows] for k in range(len(turn[c])))


SETTINGS = ("fs", "fmin", "fmax", "maxlag", "segment", "overlap", "max_over_std", "substack_hours")


def _settings(c, fs):
    return dict(
        fs=fs,
        fmin=float(c["fmin_hz"]),
        fmax=float(c["fmax_hz"]),
        maxlag=float(c["maxlag_s"]),
        segment=float(c["segment_s"]),
        overlap=float(c["overlap"]),
        max_over_std=float(c["max_over_std"]),
        substack_hours=int(c["substack_hours"]),
    )


def _reusable(path, opt, names, made, pairs):
    if not os.path.exists(path):
        return False
    try:
        with h5py.File(path, "r") as h:
            same = h.attrs.get("format") == DAY_FORMAT and all(h.attrs.get(k) == opt[k] for k in SETTINGS)
            requested = list(h["requested"][:].astype(str)) if "requested" in h else None
            same = same and requested == names and h.attrs.get("cleaned") == made
            return same and h.attrs.get("pairs") == pairs
    except OSError:
        return False


G = {}  # per worker process: what every day needs (set by _init)


def _day_pairs(names):
    """Map the selected global pairs to today's sorted stations without enumerating all possible pairs."""
    pos = G["station_pos"]
    iu, ju = G["pair_i"], G["pair_j"]
    if len(names) == len(pos):
        return iu, ju, np.arange(iu.size)
    local = np.full(len(pos), -1, np.int64)
    local[[pos[name] for name in names]] = np.arange(len(names))
    present = local >= 0
    gp = np.flatnonzero(present[iu] & present[ju])
    return local[iu[gp]], local[ju[gp]], gp


def _pairs_key(iu, ju, turn=None):
    """Local indices are stable when global pair numbers change. The cache checks requested names separately.  turn:
    the rotation of the pairs to TT and RR, which follows from the station coordinates."""
    digest = hashlib.sha1(b"" if turn is None else np.ascontiguousarray(turn))
    for indices in (iu, ju):
        digest.update(np.ascontiguousarray(indices, dtype="<i8"))
    return digest.hexdigest()


def _skipped(path, name, why):
    if os.path.exists(path):  # this day's file of an earlier run would otherwise enter the stack
        os.remove(path)
    return name, why + ": skipped", 0


def _init(shared, threads):
    import numba

    G.update(shared)
    G["threads"] = threads
    numba.set_num_threads(max(1, min(threads, numba.config.NUMBA_NUM_THREADS)))
    resources.limit_threads(1)


def _one_day(src):
    opt = G["opt"]
    name = os.path.basename(src)[:-3]
    path = os.path.join(G["out_dir"], name + ".h5")
    with h5py.File(src, "r") as h:
        want = sorted(set(s.decode() for s in h["stations"][:]) & G["names"])
        made = h.attrs.get("revision") or h.attrs["made"]
    if len(want) < 2:
        return _skipped(path, name, "fewer than two stations")
    iu, ju, gp = _day_pairs(want)
    if not gp.size:
        return _skipped(path, name, "no selected pair")
    turn = None if G.get("turn") is None else G["turn"][:, :, gp]
    pairs = _pairs_key(iu, ju, turn)
    if _reusable(path, opt, want, made, pairs):
        with h5py.File(path, "r+") as h:  # the same pairs; their indices into stack.h5 may have moved
            have = list(h["stations"][:].astype(str))
            h["pair"][...] = gp if have == want else _day_pairs(have)[2]
        return name, "reused (same settings, cleaned day and pairs)", 0
    start = time.time()
    active = np.zeros(len(want), bool)
    active[iu] = active[ju] = True
    have, X, OK, _ = clean.load_day(src, [s for s, k in zip(want, active) if k])
    keep = OK.any(axis=1)
    if not keep.all():
        have, X, OK = [s for s, k in zip(have, keep) if k], X[keep], OK[keep]
    if have != want:
        iu, ju, gp = _day_pairs(have)
        if not gp.size:
            return _skipped(path, name, "no selected pair with data")
        turn = None if turn is None else G["turn"][:, :, gp]
    nsub = 24 // opt["substack_hours"]
    ccf, count, used, gapfree = day_ccf(X, OK, iu, ju, opt, nsub, G["threads"], turn)
    with h5py.File(path + ".tmp", "w") as h:
        if turn is None:
            h["ccf"] = ccf
        else:
            h["ccf"], h["ccf_rr"] = np.split(ccf, 2, axis=2)
            h.attrs["wave"] = "love"
        h["count"] = count
        h["pair"] = gp
        h["stations"] = np.array(have, "S")
        h["segments_used"] = used
        h["segments_gapfree"] = gapfree
        h.attrs.update(opt)
        h["requested"] = np.array(want, "S")  # a dataset: an attribute holds at most 64 KiB (about 4000 names)
        h.attrs["format"] = DAY_FORMAT
        h.attrs["cleaned"] = made
        h.attrs["pairs"] = pairs
    os.replace(path + ".tmp", path)
    return name, "%d stations, %d pairs, %.0f s" % (len(have), gp.size, time.time() - start), int(used.sum())


def rejected_by_station(day_files):
    """Fraction of each station's gap-free segments rejected by the window quality control -> {station: fraction}."""
    used, gapfree = {}, {}
    for f in day_files:
        with h5py.File(f, "r") as h:
            for s, u, g in zip(h["stations"][:].astype(str), h["segments_used"][:], h["segments_gapfree"][:]):
                used[s] = used.get(s, 0) + int(u)
                gapfree[s] = gapfree.get(s, 0) + int(g)
    return {s: 1.0 - used[s] / gapfree[s] for s in gapfree if gapfree[s]}


def stack_days(day_files, npair, nlag, method="linear", threads=1, keys=None):
    """Stack of the sub-stacks of the days -> (ccf [pair, lag] float32, count [pair], weights [sub-stack, pair] or
    None, sub-stacks down-weighted, sub-stacks with data).

    linear: the average of all segments, sum_k count_k ccf_k / sum_k count_k (Bensen et al. 2007).
    robust: the same weighted mean with each sub-stack's count multiplied by the square of its Huber weight (Huber
    1981; iteratively reweighted, starting from the median trace): a sub-stack whose misfit to the stack, sqrt(count) x its L2 distance,
    exceeds median + 2 x max(1.4826 MAD, 0.25 median) of the pair's misfits gets the weight (threshold / misfit)^2
    (robust stacking of sub-stacks: Pavlis & Vernon 2010; compared for noise correlations by Yang et al. 2023).
    One scalar per sub-stack: no change of the waveform; on stationary noise it is the linear stack.  The weights
    (counts times these) go into stack.h5, for the jackknife of swant disp.
    nlag: the samples of all components one after the other (_traces): TT and RR of a sub-stack share its weight."""
    if method == "linear":
        tot = np.zeros((npair, nlag))
        cnt = np.zeros(npair, np.int64)
        for f in day_files:
            with h5py.File(f, "r") as h:
                gp = h["pair"][:]
                counts = h["count"]
                for s in range(counts.shape[0]):
                    for start in range(0, gp.size, PAIR_CHUNK):
                        block = slice(start, start + PAIR_CHUNK)
                        idx = gp[block]
                        c = counts[s, block]
                        tot[idx] += c.astype(np.float64)[:, None] * _traces(h, s, block, keys)
                        cnt[idx] += c
        tot /= np.maximum(cnt, 1)[:, None]
        return tot.astype(np.float32), cnt, None, 0, 0
    with ExitStack() as opened:
        meta, nsub = [], 0
        keep_open = len(day_files) <= STACK_OPEN_FILES
        for f in day_files:
            with ExitStack() as temporary:
                h = (opened if keep_open else temporary).enter_context(h5py.File(f, "r"))
                gp = h["pair"][:]
                ns = h["count"].shape[0]
                meta.append((h if keep_open else f, gp, nsub, ns, bool(np.all(gp[1:] >= gp[:-1]))))
                nsub += ns
        return _stack_robust(meta, nsub, npair, nlag, threads, keys)


def _stack_robust(meta, nsub, npair, nlag, threads, keys):
    tot = np.zeros((npair, nlag), np.float64)
    cnt = np.zeros(npair, np.int64)
    weights = np.zeros((nsub, npair), np.float32)
    # Account for the stack, its float32 conversion, the pair indices and the
    # counts before spending memory on the read-ahead buffer.
    fixed = tot.nbytes + tot.size * 4 + cnt.nbytes + weights.nbytes + sum(gp.nbytes for _, gp, *_ in meta)
    available = resources.available_memory()
    budget = STACK_CHUNK_BYTES * (2 if threads > 1 else 1)
    if available:
        budget = min(budget, max(0, int(available * resources.MEMORY_FRACTION) - fixed))
    longest_day = max((ns for _, _, _, ns, _ in meta), default=0)
    per_pair = max(1, nsub * (nlag * 4 + 4) + longest_day * (nlag * 8 + 4) + 8)
    prefetch = threads > 1 and budget >= 2 * per_pair
    chunk = max(1, min(npair, PAIR_CHUNK, (budget // (2 if prefetch else 1)) // per_pair))
    ahead = prefetch and npair > chunk
    buffers = [
        (np.empty((nsub, chunk, nlag), np.float32), np.empty((nsub, chunk), np.int32)) for _ in range(2 if ahead else 1)
    ]
    # Reuse the memory into which the consecutive daily records are read.
    scratch = np.empty((longest_day, chunk, nlag), np.float32)

    def read_block(c0, buffer, scratch):
        c1 = min(npair, c0 + chunk)
        sub, sub_cnt = buffer
        sub, sub_cnt = sub[:, : c1 - c0], sub_cnt[:, : c1 - c0]
        # The kernel reads traces only where the count is positive. Those
        # traces are filled below; missing pairs need only a zero count.
        sub_cnt.fill(0)
        for source, gp, s0, ns, ordered in meta:
            if ordered:
                lo, hi = np.searchsorted(gp, (c0, c1))
                if lo == hi:
                    continue
                cols = slice(lo, hi)
            else:  # also accept older or hand-assembled files with unsorted pair IDs
                cols = np.flatnonzero((gp >= c0) & (gp < c1))
                if not cols.size:
                    continue
            with ExitStack() as temporary:
                h = source if isinstance(source, h5py.File) else temporary.enter_context(h5py.File(source, "r"))
                local = gp[cols] - c0
                if ordered and keys is None and "ccf_rr" not in h and h["ccf"].dtype == np.float32:
                    h["ccf"].read_direct(scratch, np.s_[:, cols, :], np.s_[:ns, : local.size, :])
                    traces = scratch[:ns, : local.size]
                else:
                    traces = _traces(h, slice(None), cols, keys)
                sub[s0 : s0 + ns, local] = traces
                sub_cnt[s0 : s0 + ns, local] = h["count"][:, cols]
        return sub, sub_cnt

    down = active = 0
    with ExitStack() as reading:
        reader = reading.enter_context(ThreadPoolExecutor(1)) if ahead else None
        pending = reader.submit(read_block, 0, buffers[0], scratch) if ahead else None
        slot = 0
        for c0 in range(0, npair, chunk):
            c1 = min(npair, c0 + chunk)
            sub, sub_cnt = pending.result() if ahead else read_block(c0, buffers[slot], scratch)
            slot = 1 - slot if ahead else 0
            pending = reader.submit(read_block, c1, buffers[slot], scratch) if ahead and c1 < npair else None
            cnt[c0:c1] = sub_cnt.sum(axis=0)
            d, a = K.huber_stack_chunk(sub, sub_cnt, tot[c0:c1], weights[:, c0:c1], threads=threads - int(ahead))
            down, active = down + d, active + a
            del sub, sub_cnt
    del buffers, scratch
    return tot.astype(np.float32), cnt, weights, down, active


def _traces(h, s, rows, keys=None):
    """Sub-stacks s of the pairs rows of a day file: the lags of ccf, followed for Love waves by those of ccf_rr."""
    if keys is not None:
        return np.concatenate([h[key][s, rows] for key in keys], axis=-1)
    if "ccf_rr" not in h:
        return h["ccf"][s, rows]
    return np.concatenate([h["ccf"][s, rows], h["ccf_rr"][s, rows]], axis=-1)


def pairs_of(names, coords, max_dist=None):
    """Pairs (i < j) of the sorted names with distance (km, WGS84) and azimuth from station 1 to 2.  With max_dist
    the candidates are first those within it on a sphere, 1 % wider (a k-d tree of the stations: the ellipsoid
    differs from the sphere by less), not every pair of a large array."""
    lon = np.array([coords[n]["lon"] for n in names])
    lat = np.array([coords[n]["lat"] for n in names])
    if max_dist:
        from scipy.spatial import cKDTree

        lo, la = np.radians(lon), np.radians(lat)
        xyz = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
        chord = 2 * np.sin(min(np.pi, 1.01 * float(max_dist) / geo.EARTH_RADIUS_KM) / 2)
        cand = cKDTree(xyz).query_pairs(chord, output_type="ndarray").reshape(-1, 2)
        cand = cand[np.lexsort((cand[:, 1], cand[:, 0]))]  # i < j, in the order of np.triu_indices
        iu, ju = cand[:, 0].astype(np.int64), cand[:, 1].astype(np.int64)
    else:
        iu, ju = np.triu_indices(len(names), 1)
    d, az = geo.geodesic_km(lon[iu], lat[iu], lon[ju], lat[ju])
    d, az = np.atleast_1d(d), np.atleast_1d(az)
    keep = np.ones(iu.size, bool) if not max_dist else d <= float(max_dist)
    return iu[keep], ju[keep], d[keep], az[keep]


def cleaned(cfg):
    """The cleaned days and stations of swant clean within the selection of data.* -> (files, names, coords, fs)."""
    folder = data_dir(cfg, "1_clean")
    table = need(cfg, "1_clean", "stations_used.csv")
    coords = stations.read_csv(table)
    left_out = set(cfg["data"]["exclude_stations"])
    if left_out - set(coords):  # stations without data, or names that do not exist
        stations.excluded(cfg, stations.read_table(cfg["data"]["station_file"]))
    names = sorted(set(coords) - left_out)
    lo, hi = cfg["data"]["start_date"], cfg["data"]["end_date"]
    files = []
    for f in sorted(glob.glob(os.path.join(folder, "days", "*.h5"))):
        day = os.path.basename(f)[:-3]
        if (lo is None or day >= str(lo)) and (hi is None or day <= str(hi)):
            files.append(f)
    if not files:
        raise R.DataError("no cleaned day in %s within data.start_date / end_date: run `swant clean`" % folder)
    rates = set()
    for f in files:
        with h5py.File(f, "r") as h:
            rates.add(float(h.attrs["fs"]))
    if len(rates) > 1:
        raise R.DataError("the cleaned days have different sampling rates %s: run `swant clean` again" % sorted(rates))
    fs = rates.pop()
    if cfg["clean"]["fs_hz"] is not None and float(cfg["clean"]["fs_hz"]) != fs:
        raise R.DataError(
            "the cleaned days are at %g Hz but clean.fs_hz is %g: run `swant clean` again"
            % (fs, float(cfg["clean"]["fs_hz"]))
        )
    return files, names, {n: coords[n] for n in names}, fs


def run(cfg):
    from . import cross_terms, station_days

    love = C.check_horizontal(cfg)
    if cfg["correlations"]["folder"]:
        return read_correlations.run(cfg)
    C.check_cc(cfg)
    # the checks of the settings against swant clean's results before the step starts: a mistake leaves the results
    # and figures of the last swant cc as they are
    sources, names, coords, fs = cleaned(cfg)
    C.check_fs(fs, float(cfg["cc"]["fmax_hz"]), "the sampling rate of the cleaned days")
    C.check_samples(cfg, fs)
    if cfg["data"]["response"]:
        with h5py.File(sources[0], "r") as h:
            pre = list(h.attrs["prefilter_hz"])
        if pre and (pre[0] > cfg["cc"]["fmin_hz"] + 1e-9 or pre[1] < cfg["cc"]["fmax_hz"] - 1e-9):
            raise R.DataError(
                "the responses were removed with a pre-filter flat over %s Hz, not the whole "
                "correlation band: run `swant clean` again" % pre
            )
    if len(names) < 2:
        raise R.DataError("fewer than two cleaned stations (after data.exclude_stations)")
    iu, ju, dist, az = pairs_of(names, coords, cfg["cc"]["max_distance_km"])
    if not iu.size:
        raise C.ConfigError("cc.max_distance_km %g km leaves no pair" % float(cfg["cc"]["max_distance_km"]))
    turn = None
    if cfg["data"]["wave"] == "love":
        lon, lat = (np.array([coords[n][k] for n in names]) for k in ("lon", "lat"))
        turn = horizontals.rotation(lon[iu], lat[iu], lon[ju], lat[ju])
    ncomp = 1 if turn is None else 2
    horizontal = cross_terms.cleaned(love, fs, cfg) if love else None
    with Step(cfg, "2_cc", ["data", "cc", "cores"], love=love, love_folder="1_clean") as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        step.derive("fs_hz", fs, "sampling rate of the cleaned days (1_clean/data/days)")
        step.say(
            "%d stations, %d pairs, %d cleaned days (%s to %s) at %g Hz"
            % (
                len(names),
                iu.size,
                len(sources),
                os.path.basename(sources[0])[:-3],
                os.path.basename(sources[-1])[:-3],
                fs,
            )
        )
        opt = _settings(cfg["cc"], fs)
        nsub = len(sources) * (24 // opt["substack_hours"])
        if nsub < 3:  # the error estimate of swant disp leaves one sub-stack out at a time
            step.say(
                "WARNING: %d sub-stacks (%d days x 24 / cc.substack_hours %d): swant disp's jackknife needs at least 3; "
                "use a shorter cc.substack_hours now, or set disp.max_jackknife_rel: null"
                % (nsub, len(sources), opt["substack_hours"])
            )
        nlag = 2 * int(round(opt["maxlag"] * opt["fs"])) + 1
        nband = int((opt["fmax"] - opt["fmin"]) * opt["segment"]) + 1  # frequencies of the band
        day_bytes = (
            len(names) * R.DAY * opt["fs"] * (4 * ncomp + 1)  # the day's data and mask
            + ncomp * iu.size * nlag * 4 * (24 // opt["substack_hours"] + 2)  # correlations of the sub-stacks
            + ncomp**2 * iu.size * nband * 16  # the pair sums of a time bin (complex128)
            + ncomp * SEGMENT_BLOCK * len(names) * nband * 8  # the spectra of a block of segments (complex64)
        )
        nproc = resources.parallel(len(sources), n_cores, day_bytes * 1.5)
        threads = max(1, n_cores // nproc)
        step.say("days in parallel: %d, threads each: %d (about %.1f GB per day)" % (nproc, threads, day_bytes / 1e9))
        out_dir = step.path("days")
        os.makedirs(out_dir, exist_ok=True)
        shared = dict(
            opt=opt,
            out_dir=out_dir,
            names=set(names),
            station_pos={n: k for k, n in enumerate(names)},
            pair_i=iu,
            pair_j=ju,
            turn=turn,
        )
        with resources.processes(nproc, initializer=_init, initargs=(shared, threads)) as ex:
            for k, f in enumerate(as_completed([ex.submit(_one_day, s) for s in sources])):
                day, msg, _ = f.result()
                step.say("  day %s: %s   [%d/%d]" % (day, msg, k + 1, len(sources)))
        files = [os.path.join(out_dir, os.path.basename(f)) for f in sources]
        files = [f for f in files if os.path.exists(f)]
        stale = set(os.listdir(out_dir)) - {os.path.basename(f) for f in files}
        for f in sorted(stale):  # days outside the present selection would otherwise enter the stack
            os.remove(os.path.join(out_dir, f))
            step.say("  removed %s (not a day of this run)" % f)
        if not files:
            raise R.DataError("no day has data for both stations of a selected pair")
        rej = rejected_by_station(files)
        if rej:
            worst = max(rej, key=rej.get)
            many = sorted(s for s, r in rej.items() if r > 0.5)
            step.say(
                "segments not used (detrended peak above cc.max_over_std x the station-day median window RMS, "
                "or zero residual), per "
                "station: median %.1f %%, largest %.1f %% (%s); stations above 50 %%: %s"
                % (100 * np.median(list(rej.values())), 100 * rej[worst], worst, ", ".join(many) or "none")
            )
        method = cfg["cc"]["stack_method"]
        step.say("stacking %d days (%s)" % (len(files), method))
        ccf, cnt, weights, down, active = stack_days(files, iu.size, ncomp * nlag, method, n_cores)
        ccf, rr = ccf[:, :nlag], (None if turn is None else ccf[:, nlag:])
        if method == "robust" and active:
            step.say(
                "robust stack: %d of %d sub-stacks with data down-weighted (%.1f %%)"
                % (down, active, 100 * down / active)
            )
        if not (cnt > 0).any():
            raise R.DataError(
                "no selected pair has a common usable segment. Check cc.segment_s, gaps in 1_clean, flat "
                "records and the cc.max_over_std rejection rates"
            )
        pairs = stack.pair_table(names, coords, iu, ju, dist, az)
        days = [os.path.basename(f) for f in files]
        cross = (
            cross_terms.run(step, sources, horizontal, shared, names, coords, nlag, nband, method, n_cores)
            if horizontal
            else None
        )
        stack.write(cfg, step, ccf, rr, cnt, weights, pairs, days, opt | {"stack_method": method}, cross=cross)
        station_days.run(cfg, step, files, n_cores)
        with_data = int((cnt > 0).sum())
        step.number("stations", len(names))
        step.number("pairs", int(iu.size))
        step.number("pairs with data", with_data)
        step.number("days", len(files))
        step.number("median segments per pair", int(np.median(cnt[cnt > 0])) if with_data else 0)
        step.draw()
