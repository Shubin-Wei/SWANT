"""Every pair of the stack measured in parallel (swant disp): the branch of the correlation, the delete-one-group stacks
from the day files, and the worker processes; the measurement of one pair is swant.dispersion.measure_pair."""

import json
import os
from time import monotonic

import numpy as np

from .dispersion import REASONS, accepted, measure_pair
from .periods import by_period, told, told_band
from .signal import branches
from .spectral_lines import apply_notches


def branch_snr(pos, neg, dist, fs, vel, f_low):
    """Signal-to-noise ratio of the positive lags pos and the time-reversed negative lags neg [n, nt] of pairs dist
    [n] km apart -> (snr_pos [n], snr_neg [n]): the largest |amplitude| between the arrivals of the velocities vel =
    (fastest, slowest) over the rms after that window (two periods of f_low after its end to the end of the lag
    window, at least the last 15 %), the windows of measure_pair (Bensen et al. 2007)."""
    t = np.arange(pos.shape[-1]) / fs
    d = np.atleast_1d(np.asarray(dist, float))[:, None]
    end = d / vel[1]
    sig = (t >= d / vel[0] - 0.5 / fs) & (t <= end + 0.5 / fs)  # at least one sample
    noise = t > np.minimum(end + 2.0 / f_low, 0.85 * t[-1])

    def snr(y):
        rms = np.sqrt(np.sum(np.where(noise, y, 0.0) ** 2, axis=-1) / noise.sum(axis=-1))
        return np.max(np.where(sig, np.abs(y), 0.0), axis=-1) / (rms + 1e-30)

    return snr(pos), snr(neg)


SIDES_DIFFER = 0.1  # convention: a fifth of the values with unrelated sides
SIDES = {0: (0.5, 0.5), 1: (1.0, 0.0), -1: (0.0, 1.0)}  # side: weights of the positive and the negative lags


def side_of(pos, neg, dist, fs, vel, f_low, branch):
    """Branch measured for a pair (one-sided pos, neg [nt]): 0 the symmetric component, or with branch = stronger 1
    (positive lags) or -1 (negative lags), the one with the higher branch_snr."""
    if branch == "symmetric":
        return 0
    sp, sn = branch_snr(pos[None], neg[None], dist, fs, vel, f_low)
    return 1 if sp[0] >= sn[0] else -1


def one_sided(pos, neg, side):
    a, b = SIDES[side]
    return a * pos + b * neg


G = {}


def _init(shared):
    import h5py

    from . import resources

    G.update(shared)
    resources.limit_threads(1)
    # the stack stays open in the worker; the day files are opened when a task needs them (a worker holding every
    # day of a long survey open would run out of file handles), their pair indices read once
    G["stack_file"] = h5py.File(G["stack"], "r")
    G["has_weights"] = "weights" in G["stack_file"]
    G["one_sided"] = G["stack_file"].attrs.get("one_sided", False)  # correlations read from one-sided files
    G["notches"] = json.loads(G["stack_file"].attrs.get("notches_hz", "[]"))
    G["day_pairs"], G["day_subs"] = [], []
    for f in G["day_files"]:
        with h5py.File(f, "r") as h:
            G["day_pairs"].append(h["pair"][:])
            G["day_subs"].append(h["count"].shape[0])


def _chunk(idx):
    """Measure the pairs idx (increasing indices of the stack)."""
    fs, maxlag = G["fs"], G["maxlag"]
    h = G["stack_file"]
    x = h["ccf"][idx].astype(np.float64)
    dist = h["dist_km"][idx]
    subs, wts = _substacks(idx)
    if G["notches"] and subs.size:  # the sub-stacks get the notches of the stack (swant cc, cc.notch_hz)
        subs = apply_notches(subs, fs, G["notches"])
    if G["has_weights"]:  # robust stack (swant cc): the jackknife removes each sub-stack with its stack weight
        wts = h["weights"][:, idx].astype(np.float64)
    w_tot = wts.sum(axis=0)  # linear: the segment count of the stack
    total = x * w_tot[:, None]
    res = []
    for q in range(len(idx)):  # pairs with data only (measure_all)
        pos, neg = branches(x[q : q + 1], fs, maxlag)
        side = side_of(pos[0], neg[0], dist[q], fs, G["vel"], G["freqs"][0], G["p"]["branch"])
        sym = one_sided(pos[0], neg[0], side)
        sets = delete_one_stacks(total[q], w_tot[q], subs[:, q], wts[:, q], fs, maxlag, sym.size, side)
        cr, ur = (r[idx[q]] if r.ndim == 2 else r for r in (G["c_ref"], G["u_ref"]))  # one per pair: 3-D model
        left = (wts[:, q] > 0) & (wts[:, q] < w_tot[q])  # the groups delete_one_stacks leaves out
        res.append(measure_pair(sym, sets, dist[q], fs, G["freqs"], cr, ur, G["p"], wts[left, q] / w_tot[q]))
        res[-1]["side"] = side
        res[-1]["side_gap"] = (  # NaN: both sides hold the same samples and say nothing of each other
            np.nan if G["one_sided"] else side_gap(pos[0], neg[0], sym, dist[q], fs, G["freqs"], cr, ur, G["p"])
        )
    return idx, res


def side_gap(pos, neg, sym, dist, fs, freqs, c_ref, u_ref, p):
    """Cycles (0 to 0.5) between the phases of the positive and the negative lags at the arrival, through the filters of
    the measured signal sym.  The direct wave of even noise is on both sides, a wave from a nearby source on one."""
    m = measure_pair(
        sym, np.array([pos, neg]), dist, fs, freqs, c_ref, u_ref, {**p, "max_jackknife_rel": None}, each=True
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        gap = np.abs(np.subtract(*(dist * freqs / m["subset_c"]))) % 1
    return np.minimum(gap, 1 - gap)


def sides_apart(gap, ok):
    """The share of the accepted values ok [pair, frequency] whose two lag sides are a quarter of a cycle or more apart
    (unrelated sides: half of the values), and where it is more than SIDES_DIFFER -> ([frequency], [frequency])."""
    known = ok & np.isfinite(gap)
    n = known.sum(axis=0)
    share = np.sum(known & (gap >= 0.25), axis=0) / np.maximum(n, 1)
    return share, (share > SIDES_DIFFER) & (n >= 10)


def sides_differ(gap, ok, freqs, log=print, line=False):
    """Warns of the frequencies where the two lag sides of too many values are apart (sides_apart).  line: of a line array,
    for which swant sources and the directions of the noise do not exist."""
    share, bad = sides_apart(gap, ok)
    if bad.any():
        log(
            "WARNING: the positive and the negative lags differ by a quarter of a cycle or more for over %.0f %% of the "
            "accepted phase velocities at %d frequencies in %s; most, %.0f %%, at %s: on one side "
            "other waves are as strong as the direct wave, or the direct wave is missing. In the first case velocities can "
            "be off by whole cycles, which SWANT cannot tell pair by pair: %sleave these frequencies out "
            "(disp.fmax_hz, inv.band_hz). The second is noise from one %s of swant cc)"
            % (
                100 * SIDES_DIFFER,
                bad.sum(),
                told_band(*freqs[bad][[0, -1]], by_period(freqs)),
                100 * share[bad].max(),
                told(freqs[np.argmax(np.where(bad, share, 0))], by_period(freqs)),
                "" if line else "look for nearby sources (swant sources), or ",
                "end of the line (the two sides of ccf_image.png" if line else "direction (noise_direction.png",
            )
        )


def sides_differ_at(path, periods, log=print):
    """The warning of sides_differ again for the phase velocities of the periods (s) that a later step takes from the
    measurements.h5 path; nothing without that file (velocities measured elsewhere)."""
    import h5py

    if not os.path.exists(path):
        return
    with h5py.File(path, "r") as h:
        if "side_gap" not in h:
            return
        share, bad = sides_apart(h["side_gap"][:], accepted(h["reason"][:], h["c"][:]))
        freqs = h["freqs"][:]
    taken = bad & np.isclose(freqs[:, None] * np.asarray(list(periods)), 1, rtol=1e-4).any(axis=1)
    if taken.any():
        log(
            "WARNING: at frequencies used here the positive and the negative lags of more than %.0f %% of the phase "
            "velocities are a quarter of a cycle or more apart: %s. These velocities can be off by whole cycles (see the "
            "warning in the log of swant disp); inv.band_hz leaves frequencies out"
            % (
                100 * SIDES_DIFFER,
                ", ".join(
                    "%.0f %% at %s" % (100 * s, told(f, by_period(freqs))) for f, s in zip(freqs[taken], share[taken])
                ),
            )
        )


def delete_one_stacks(total, count, subs, wts, fs, maxlag, nt, side=0):
    """One-sided signals (side as chosen on the stack, one_sided) of the stacks without one sub-stack each -> [g, nt]
    (g = 0 when the pair's data come from fewer than two sub-stacks).  total: the stack times its segment count;
    subs, wts: the sub-stacks and their segment counts."""
    sets = []
    for s in range(len(subs)):
        w = count - wts[s]
        if wts[s] > 0 and w > 0:
            p2, n2 = branches(((total - wts[s] * subs[s]) / w)[None, :], fs, maxlag)
            sets.append(one_sided(p2[0], n2[0], side))
    return np.array(sets) if sets else np.zeros((0, nt))


def _substacks(idx):
    """Sub-stacks of the pairs idx from the day files -> (ccf [s, n, nlag], count [s, n])."""
    import h5py

    out, wts = [], []
    for f, gp, nsub in zip(G["day_files"], G["day_pairs"], G["day_subs"]):
        pos = np.clip(np.searchsorted(gp, idx), 0, max(0, gp.size - 1))
        hit = (gp[pos] == idx) if gp.size else np.zeros(len(idx), bool)
        a = np.zeros((nsub, len(idx), G["nlag"]))
        c = np.zeros((nsub, len(idx)))
        if hit.any():
            rows, at = np.unique(pos[hit], return_inverse=True)
            with h5py.File(f, "r") as h:
                a[:, hit] = h["ccf"][:, rows, :][:, at]
                c[:, hit] = h["count"][:, rows][:, at]
        out += list(a)
        wts += list(c)
    return np.array(out).reshape(len(out), len(idx), G["nlag"]), np.array(wts).reshape(len(wts), len(idx))


def measure_all(stack_path, day_files, freqs, c_ref, u_ref, p, vel, n_cores, log=print):
    """Every pair of the stack -> dict of arrays [npair, nf], and side [npair] (the branch measured, side_of); vel:
    (fastest, slowest) velocity, the signal window of disp.branch = stronger."""
    from concurrent.futures import as_completed

    import h5py

    from .resources import processes

    with h5py.File(stack_path, "r") as h:
        npair, nlag = h["ccf"].shape
        fs, maxlag = float(h.attrs["fs"]), float(h.attrs["maxlag"])
        have = np.flatnonzero(h["count"][:] > 0)  # the pairs with data; the others: no_data
    shared = dict(
        stack=stack_path,
        day_files=day_files,
        freqs=freqs,
        c_ref=c_ref,
        u_ref=u_ref,
        p=p,
        vel=vel,
        fs=fs,
        maxlag=maxlag,
        nlag=nlag,
    )
    nsub = 0
    for f in day_files:
        with h5py.File(f, "r") as h:
            nsub += h["count"].shape[0]
    # pairs per task: enough tasks for the cores, and the sub-stacks of a task within about 200 MB
    size = max(1, min(50, have.size // (4 * n_cores) or 1, int(2e8 // (8 * max(1, nsub) * nlag))))
    chunks = [have[i : i + size] for i in range(0, have.size, size)]
    nf = len(freqs)
    out = {k: np.full((npair, nf), np.nan) for k in ("c", "sigma", "u", "u_sigma", "snr", "side_gap")}
    out["reason"] = np.full((npair, nf), REASONS["no_data"], np.int32)
    out["reason"][have] = 0
    out["reason_u"] = out["reason"].copy()
    out["side"] = np.zeros(npair, np.int8)
    done, last = 0, monotonic()
    with processes(max(1, min(n_cores, len(chunks))), initializer=_init, initargs=(shared,)) as ex:
        for f in as_completed([ex.submit(_chunk, c) for c in chunks]):
            idx, res = f.result()
            for q, r in zip(idx, res):
                for k in out:
                    out[k][q] = r[k]
            done += len(idx)
            tenth = done % max(size, have.size // 10) < len(idx)
            if done == have.size or (tenth and monotonic() - last >= 1):
                last = monotonic()
                log("  pairs measured: %d / %d" % (done, have.size))
    return out
