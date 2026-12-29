"""Optional mixed-component correlations from independently cleaned Z and N/E records.

A segment must be valid in all three components. Their common whitening preserves
polarization; the ZR and RZ sub-stacks have a common robust stack weight.
"""

import os
import time
from concurrent.futures import as_completed

import h5py
import numpy as np

from . import clean, geo, resources
from . import correlate as C
from . import records as R
from .step import StepError

COMPONENTS = ((0, 1), (0, 2), (1, 0), (2, 0))  # ZN, ZE, NZ, EZ
KEYS = ("ccf_zr", "ccf_rz")


def rotation(lon1, lat1, lon2, lat2):
    """Rotate ZN, ZE, NZ, EZ to ZR and RZ, with both R along station 1 to 2."""
    theta = np.radians(geo.geodesic_km(lon1, lat1, lon2, lat2)[1])
    psi = np.radians(geo.geodesic_km(lon2, lat2, lon1, lat1)[1]) + np.pi
    zero = np.zeros_like(theta)
    return np.array([[np.cos(psi), np.sin(psi), zero, zero], [zero, zero, np.cos(theta), np.sin(theta)]])


def cleaned(love, fs, cfg):
    try:
        sources, names, _, horizontal_fs = C.cleaned(love)
        if horizontal_fs != fs:
            raise R.DataError("the vertical and horizontal cleaned days have different sampling rates")
        if love["data"]["response"]:
            with h5py.File(sources[0], "r") as h:
                pre = list(h.attrs["prefilter_hz"])
            if pre and (pre[0] > cfg["cc"]["fmin_hz"] + 1e-9 or pre[1] < cfg["cc"]["fmax_hz"] - 1e-9):
                raise R.DataError(
                    "the response pre-filter does not cover the correlation band: run `swant clean` again"
                )
    except (StepError, R.DataError) as exc:
        raise StepError("cc.horizontal_config (%s): %s" % (love["_file"], exc)) from exc
    return {os.path.basename(f): f for f in sources}, set(names)


def day_bytes(nsta, npair, nlag, nband, opt):
    return (
        nsta * R.DAY * opt["fs"] * (3 * 4 + 1)
        + 2 * npair * nlag * 4 * (24 // opt["substack_hours"] + 2)
        + len(COMPONENTS) * npair * nband * 16
        + 3 * C.SEGMENT_BLOCK * nsta * nband * 8
    )


def _one_day(src, horizontal):
    opt = C.G["opt"]
    name = os.path.basename(src)[:-3]
    path = os.path.join(C.G["out_dir"], name + ".h5")
    names, revisions = C.G["names"].copy(), []
    for source in (src, horizontal):
        with h5py.File(source, "r") as h:
            names &= set(h["stations"][:].astype(str))
            revisions.append(h.attrs.get("revision") or h.attrs["made"])
    want = sorted(names)
    if len(want) < 2:
        return C._skipped(path, name, "fewer than two three-component stations")
    iu, ju, gp = C._day_pairs(want)
    if not gp.size:
        return C._skipped(path, name, "no selected three-component pair")
    turn = C.G["turn"][:, :, gp]
    pairs = C._pairs_key(iu, ju, turn)
    made = "|".join(revisions)
    if C._reusable(path, opt, want, made, pairs):
        with h5py.File(path, "r+") as h:
            h["pair"][:] = C._day_pairs(list(h["stations"][:].astype(str)))[2]
        return name, "reused (same settings, cleaned days and pairs)", 0
    start = time.time()
    active = np.zeros(len(want), bool)
    active[iu] = active[ju] = True
    wanted = [s for s, keep in zip(want, active) if keep]
    have, Z, ok_z, _ = clean.load_day(src, wanted)
    _, NE, ok_h, _ = clean.load_day(horizontal, wanted)
    ok = ok_z & ok_h
    X = np.empty((len(have), 3, Z.shape[-1]), np.float32)
    X[:, 0], X[:, 1:] = Z, NE
    del Z, NE, ok_z, ok_h
    iu, ju, gp = C._day_pairs(have)
    turn = C.G["turn"][:, :, gp]
    nsub = 24 // opt["substack_hours"]
    ccf, count, _, _ = C.day_ccf(X, ok, iu, ju, opt, nsub, C.G["threads"], turn, COMPONENTS)
    with h5py.File(path + ".tmp", "w") as h:
        h[KEYS[0]], h[KEYS[1]] = np.split(ccf, 2, axis=2)
        h["count"], h["pair"] = count, gp
        h["stations"], h["requested"] = np.array(have, "S"), np.array(want, "S")
        h.attrs.update(opt)
        h.attrs.update(format=C.DAY_FORMAT, cleaned=made, pairs=pairs)
    os.replace(path + ".tmp", path)
    return name, "%d stations, %d pairs, %.0f s" % (len(have), gp.size, time.time() - start), 0


def run(step, sources, horizontal, shared, names, coords, nlag, nband, method, cores):
    files, horizontal_names = horizontal
    out_dir = step.path("days_cross")
    os.makedirs(out_dir, exist_ok=True)
    iu, ju = shared["pair_i"], shared["pair_j"]
    lon, lat = (np.array([coords[n][k] for n in names]) for k in ("lon", "lat"))
    common = [s for s in sources if os.path.basename(s) in files]
    shared = shared | dict(
        out_dir=out_dir,
        names=shared["names"] & horizontal_names,
        turn=rotation(lon[iu], lat[iu], lon[ju], lat[ju]),
    )
    step.say("ZR and RZ: %d common days; three-component whitening and shared sub-stack weights" % len(common))
    size = day_bytes(len(names), iu.size, nlag, nband, shared["opt"])
    nproc = resources.parallel(len(common), cores, size * 1.5)  # the days of ZZ are finished: their memory is free
    threads = max(1, cores // nproc)
    step.say("days in parallel: %d, threads each: %d (about %.1f GB per day)" % (nproc, threads, size / 1e9))
    with resources.processes(nproc, initializer=C._init, initargs=(shared, threads)) as ex:
        jobs = [ex.submit(_one_day, s, files[os.path.basename(s)]) for s in common]
        for k, f in enumerate(as_completed(jobs)):
            day, msg, _ = f.result()
            step.say("  cross day %s: %s   [%d/%d]" % (day, msg, k + 1, len(jobs)))
    days = [os.path.join(out_dir, os.path.basename(f)) for f in common]
    days = [f for f in days if os.path.exists(f)]
    for f in sorted(set(os.listdir(out_dir)) - {os.path.basename(f) for f in days}):
        os.remove(os.path.join(out_dir, f))
    ccf, count, _, _, _ = C.stack_days(days, iu.size, 2 * nlag, method, cores, keys=KEYS)
    step.number("pairs with ZR and RZ", int((count > 0).sum()))
    return ccf[:, :nlag], ccf[:, nlag:], count
