"""Continuous noise records of the quick array in the model with structures (model3d.py).

    python make_quick.py OUT [--wave rayleigh|love] [--anisotropic] [--hours 24] [--cores 8]
                         [--local-source EAST NORTH SHARE]

Writes OUT/raw/<station>.mseed (10 Hz; --wave rayleigh: channel HHZ, --wave love: channels HHN and HHE) and
OUT/stations.txt.

Sources as in make_waveforms.py: 60 point sources every 120 s, uniform over a disk three times the array radius, each
with its own white noise.  The wave from a source to a station has the phase and group times T, T_g of the straight
path between them through the velocity maps (maps_3d.npz, maps_love.npz), as in make_ccfs.py (path-average
approximation, Woodhouse & Dziewonski 1984).  So the records of a 3-D model take seconds; scattering, bent rays and higher
modes are left out.  With H the Hankel functions of the second kind and an attenuation exp(-pi f T_g / Q), Q = 80:
    vertical    H0(2 pi f T) of Rayleigh waves
    horizontal  H1(2 pi f T) of Love waves, across the path, and of Rayleigh waves, along it, of equal amplitude
Every channel has local noise of its own, half the rms of the waves.

--local-source: one more source that never stops, at EAST, NORTH km, with SHARE of the energy of the waves in the
    records, the mean over the stations (vertical channel only).
"""

import argparse
import os
import time
from functools import partial
from multiprocessing import Pool

import arrays
import make_ccfs
import make_waveforms as W
import modes as M
import numba
import numpy as np
import obspy
from scipy.interpolate import CubicHermiteSpline
from scipy.signal import butter, sosfiltfilt
from scipy.special import hankel2
from threadpoolctl import threadpool_limits

FS, NFFT = 10.0, 2048  # 204.8 s: a 120 s source window plus the longest delay
BAND = (0.15, 4.6)  # Hz
STEP = int(W.CHUNK_S * FS)


@numba.njit(cache=True)
def _asymptotic(order, x, amplitude):
    """amplitude H_order^(2)(x), the asymptotic series with two terms (relative error below 1e-4 from x = 10 on)."""
    first, second = (1 / 8, -9 / 128) if order == 0 else (-3 / 8, 15 / 128)
    out = np.empty(x.shape, np.complex128)
    for k in range(x.size):
        v = x.flat[k]
        size = amplitude.flat[k] * np.sqrt(2 / (np.pi * v))
        angle = v - (0.5 * order + 0.25) * np.pi
        out.flat[k] = size * complex(np.cos(angle), -np.sin(angle)) * complex(1 + second / v**2, first / v)
    return out


def wave(order, x, amplitude):
    out = _asymptotic(order, x, amplitude)
    near = x < 10
    out[near] = amplitude[near] * hankel2(order, x[near])
    return out


def travel(src, xy, maps, f):
    """Phase 2 pi f T and amplitude exp(-pi f T_g / Q) [source, station, f] of the fundamental mode of maps.  Between
    the map frequencies the phase is the cubic Hermite spline with the group time as its slope."""
    a, b = np.repeat(src, len(xy), axis=0), np.tile(xy, (len(src), 1))
    t, tg, _ = make_ccfs.path_times(a, b, maps, 0)
    w, eye, zero = 2 * np.pi * maps["freqs"], np.eye(len(maps["freqs"])), np.zeros((len(maps["freqs"]),) * 2)
    value, slope = (CubicHermiteSpline(w, *p, axis=0)(2 * np.pi * f).T for p in ((eye, zero), (zero, eye)))
    phase = (w * t) @ value + tg @ slope
    group = tg @ np.array([np.interp(f, maps["freqs"], e) for e in eye])
    shape = len(src), len(xy), len(f)
    return phase.reshape(shape), np.exp(-np.pi * f * group / W.Q).reshape(shape)


def one_thread():
    """In a worker process: the windows run in parallel, not the arithmetic within one."""
    numba.set_num_threads(1)
    threadpool_limits(1)


def in_band(maps):
    """The maps at the frequencies of BAND and one beyond each end."""
    f = maps["freqs"]
    k = slice(np.searchsorted(f, BAND[0]) - 1, np.searchsorted(f, BAND[1]) + 1)
    return dict(x=maps["x"], freqs=f[k], **{q: maps[q][:, k] for q in ("c", "u", "bg_c", "bg_u")})


def chunk(i, xy, rayleigh, love, local=None):
    """The records of the sources of window i -> (i, array [channel, station, NFFT]); with a local source its records
    are a second channel."""
    f = np.fft.rfftfreq(NFFT, 1 / FS)
    band = np.flatnonzero((f > BAND[0]) & (f < BAND[1]))
    taper = np.sqrt(make_ccfs.taper_of(f[band], 1.1 * BAND[0], 0.9 * BAND[1]))
    src, rng = W.sources(i, xy, W.SEED)
    if local is not None:
        src = np.r_[src, [local]]
    S = np.fft.rfft(rng.standard_normal((len(src), STEP)), NFFT, axis=1)[:, band] * taper
    phase, amp = travel(src, xy, rayleigh, f[band])
    if love is None:
        G = wave(0, phase, amp)
        kinds = [slice(None)] if local is None else [slice(-1), slice(-1, None)]
        u = np.stack([np.einsum("sf,skf->kf", S[k], G[k]) for k in kinds])
    else:
        d = xy[None] - src[:, None]
        e, n = np.moveaxis(d / np.hypot(d[..., 0], d[..., 1])[..., None], 2, 0)  # the direction of the path
        along = wave(1, phase, amp)
        T = np.fft.rfft(rng.standard_normal((len(src), STEP)), NFFT, axis=1)[:, band] * taper  # its own noise
        across = wave(1, *travel(src, xy, love, f[band]))
        u = np.stack([np.einsum("sf,sk,skf->kf", S, r, along) + np.einsum("sf,sk,skf->kf", T, t, across)
                      for r, t in ((n, -e), (e, n))])  # fmt: skip
    full = np.zeros((*u.shape[:2], f.size), np.complex128)
    full[..., band] = u
    return i, np.fft.irfft(full, NFFT, axis=2).astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--wave", choices=("rayleigh", "love"), default="rayleigh")
    ap.add_argument("--anisotropic", action="store_true", help="Love waves of the model with Vsh/Vsv (model3d.gamma)")
    ap.add_argument("--hours", type=float, default=24.0)
    ap.add_argument("--cores", type=int, default=os.cpu_count())
    ap.add_argument("--local-source", type=float, nargs=3, metavar=("EAST", "NORTH", "SHARE"))
    a = ap.parse_args()
    if a.wave == "love" and a.local_source:
        ap.error("--local-source is for the vertical channel (--wave rayleigh)")
    t0 = time.time()
    xy, names = arrays.stations("quick")
    rayleigh = in_band(np.load(os.path.join(M.HERE, "maps_3d.npz")))
    love = in_band(make_ccfs.love_maps(a.anisotropic)) if a.wave == "love" else None
    channels = ("HHN", "HHE") if a.wave == "love" else ("HHZ",)
    n, windows = int(a.hours * 3600 * FS), int(np.ceil(a.hours * 3600 / W.CHUNK_S))
    parts = 2 if a.local_source else len(channels)
    data = np.zeros((parts, len(xy), n + 2 * NFFT), np.float32)
    with Pool(a.cores, initializer=one_thread) as pool:
        local = a.local_source and a.local_source[:2]
        work = partial(chunk, xy=xy, rayleigh=rayleigh, love=love, local=local)
        for i, u in pool.imap_unordered(work, range(-1, windows)):  # one window before the start
            data[..., (i + 1) * STEP : (i + 1) * STEP + NFFT] += u
    data = data[..., STEP : STEP + n]
    if a.local_source:
        share = a.local_source[2]
        data = data[:1] + data[1:] * np.sqrt(share / (1 - share) * np.mean(data[0] ** 2) / np.mean(data[1] ** 2))
    rng = np.random.default_rng(W.SEED + 1)
    sos = butter(4, BAND, btype="band", fs=FS, output="sos")
    os.makedirs(os.path.join(a.out, "raw"), exist_ok=True)
    for k, name in enumerate(names):
        st = obspy.Stream()
        for c, u in zip(channels, data[:, k]):
            u = u + 0.5 * u.std() * sosfiltfilt(sos, rng.standard_normal(n)).astype(np.float32)
            header = dict(network="SY", station=name, channel=c, sampling_rate=FS, starttime=obspy.UTCDateTime(W.START))
            st.append(obspy.Trace(u, header))
        st.write(os.path.join(a.out, "raw", name + ".mseed"), format="MSEED", encoding="FLOAT32")
    with open(os.path.join(a.out, "stations.txt"), "w") as fh:
        fh.write("network station longitude latitude elevation\n")
        fh.writelines("SY %s %.6f %.6f 0\n" % (nm, *ll) for nm, ll in zip(names, zip(*arrays.to_lonlat(xy))))
    print("written: %s (%d stations, %g h, %.0f s)" % (a.out, len(names), a.hours, time.time() - t0))


if __name__ == "__main__":
    main()
