"""swant example: the records of an invented array over a known model (example_model.py), to try SWANT with.

Writes OUT/raw/<station>.mseed (vertical, 10 Hz), OUT/stations.txt and OUT/true_model.csv, the Vs of the model in the
layout of vs_model.csv.

The noise: every 120 s 60 new sources anywhere within 15 km of the centre, each with its own random signal.  The
Rayleigh wave of a source at a station at the time T of the fastest path through the model is H0(2 pi f T), the Hankel
function of the second kind, times exp(-pi f T_g / Q), Q = 80 and T_g the group time.  Higher modes and scattered waves
are left out.  Every record has local noise of its own, half the rms of the waves.
"""

import os
import time
from functools import partial

import numba
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import butter, sosfiltfilt
from scipy.special import hankel2

from . import example_model as M
from . import geo, resources

LON0, LAT0 = 105.0, 35.0  # the centre of the arrays
DAYS = dict(quick=1, dense=2, line=2)
START = "2024-01-01T00:00:00"
FS, NFFT = 10.0, 2048  # Hz; 204.8 s: a 120 s window of the sources plus the longest delay
WINDOW_S, SOURCES, REACH = 120.0, 60, 15.0  # km
BAND = (0.15, 4.6)  # Hz
Q = 80.0
GRID = np.arange(-REACH - 0.2, REACH + 0.3, 0.2)  # km, of the velocity maps
FREQS = np.geomspace(0.12, 5.0, 50)  # Hz, of the velocity maps
SEED = 7


def stations(kind):
    """The places (km east and north of the centre) [n, 2] and the names of the stations."""
    if kind == "line":
        rng = np.random.default_rng(5)
        s, aside = (np.arange(81) - 40) * 0.2, rng.uniform(-0.02, 0.02, 81)
        c, d = np.cos(M.STRIKE), np.sin(M.STRIKE)  # across the fault
        return np.c_[s * c + aside * d, -s * d + aside * c], ["L%03d" % (k + 1) for k in range(81)]
    side, spacing, shift, letter = (6, 2.0, 0.5, "Q") if kind == "quick" else (10, 1.5, 0.45, "D")
    rng = np.random.default_rng(1)
    east, north = np.meshgrid(*[(np.arange(side) - (side - 1) / 2) * spacing] * 2)
    xy = np.c_[east.ravel(), north.ravel()] + rng.uniform(-shift, shift, (side**2, 2))
    return xy, ["%s%03d" % (letter, k + 1) for k in range(len(xy))]


def lonlat(x, y):
    kx, ky = geo.km_per_degree(LAT0)
    return LON0 + np.asarray(x) / kx, LAT0 + np.asarray(y) / ky


def km(lon, lat):
    kx, ky = geo.km_per_degree(LAT0)
    return (np.asarray(lon) - LON0) * kx, (np.asarray(lat) - LAT0) * ky


def sources(windows, seed=SEED):
    """The places (km) of the sources [window, source, 2], even over a disk."""
    rng = np.random.default_rng(seed)
    r, a = REACH * np.sqrt(rng.uniform(size=(windows, SOURCES))), 2 * np.pi * rng.uniform(size=(windows, SOURCES))
    return np.stack([r * np.cos(a), r * np.sin(a)], axis=-1)


def maps(cores=1):
    """Phase velocities [freq, x, y] of the model on GRID at FREQS."""
    with resources.processes(cores, initializer=resources.limit_threads) as pool:
        return M.phase_velocity_maps(GRID, FREQS, partial(pool.map, chunksize=20))


def waves(f):
    """A function of the phase times [source, station, FREQS] (s) -> the waves [source, station, f] at the frequencies f."""
    w, one = 2 * np.pi * FREQS, np.eye(len(FREQS))
    value, slope = (CubicSpline(w, one)(2 * np.pi * f, k).T for k in (0, 1))  # of the phase w T between FREQS

    def of(times):
        phase = (w * times).reshape(-1, len(w))
        x, group = np.maximum(phase @ value, 1e-3), np.maximum(phase @ slope, 0)
        return hankel(x, np.exp(-np.pi * f * group / Q)).reshape(*times.shape[:2], len(f))

    return of


def hankel(x, amplitude):
    """amplitude H0^(2)(x): from x = 10 on by two terms of its asymptotic series (relative error below 1e-4)."""
    out = _far(x, amplitude)
    near = x < 10
    out[near] = amplitude[near] * hankel2(0, x[near])
    return out


@numba.njit(cache=True)
def _far(x, amplitude):
    out = np.empty(x.shape, np.complex128)
    for k in range(x.size):
        v = x.flat[k]
        size, angle = amplitude.flat[k] * np.sqrt(2 / (np.pi * v)), v - 0.25 * np.pi
        out.flat[k] = size * complex(np.cos(angle), -np.sin(angle)) * complex(1 - 9 / (128 * v * v), 1 / (8 * v))
    return out


def _taper(f):
    """Cosine tapers over a tenth of each end of BAND."""
    lo, hi = BAND
    rise = np.clip((f - lo) / (0.1 * lo), 0, 1) * np.clip((hi - f) / (0.1 * hi), 0, 1)
    return np.sin(0.5 * np.pi * rise)


shared = {}  # of the worker processes


def _init(times):
    resources.limit_threads()
    shared["times"] = times


def _window(i):
    """The records [station, NFFT] of the sources of window i."""
    times = shared["times"][i]
    rng = np.random.default_rng((SEED, i))
    f = np.fft.rfftfreq(NFFT, 1 / FS)
    band = np.flatnonzero((f > BAND[0]) & (f < BAND[1]))
    signal = np.fft.rfft(rng.standard_normal((len(times), int(WINDOW_S * FS))), NFFT, axis=1)[:, band] * _taper(f[band])
    u = np.zeros((times.shape[1], len(f)), np.complex128)
    u[:, band] = np.einsum("sf,skf->kf", signal, waves(f[band])(times))
    return np.fft.irfft(u, NFFT, axis=1).astype(np.float32)


def records(xy, days, cores, say=print):
    """The noise records [station, sample] of the stations at xy (km)."""
    step, n = int(WINDOW_S * FS), int(days * 86400 * FS)
    windows = n // step + 1  # one before the start
    c = maps(cores)
    say("velocity maps of the model at %d frequencies" % len(FREQS))
    numba.set_num_threads(min(cores, numba.config.NUMBA_NUM_THREADS))
    times = M.travel_times(xy, sources(windows).reshape(-1, 2), GRID, c)
    times = times.astype(np.float32).reshape(windows, SOURCES, len(xy), -1)
    say("travel times to %d stations" % len(xy))
    data = np.zeros((len(xy), n + step + NFFT), np.float32)
    with resources.processes(cores, initializer=_init, initargs=(times,)) as pool:
        for i, u in enumerate(pool.map(_window, range(windows))):
            data[:, i * step : i * step + NFFT] += u
    return data[:, step : step + n]


def run(kind, out, cores=None):
    import obspy

    if os.path.exists(os.path.join(out, "raw")):
        raise ValueError("%s exists: give a new folder" % os.path.join(out, "raw"))
    t0, say = time.time(), partial(print, flush=True)
    xy, names = stations(kind)
    say("%s: %d stations, %d day%s of noise" % (kind, len(xy), DAYS[kind], "s" if DAYS[kind] > 1 else ""))
    data = records(xy, DAYS[kind], resources.cores(cores or "auto")[0], say=say)
    rng = np.random.default_rng(SEED + 1)
    sos = butter(4, BAND, btype="band", fs=FS, output="sos")
    os.makedirs(os.path.join(out, "raw"))
    for name, u in zip(names, data):
        u += (0.5 * u.std() * sosfiltfilt(sos, rng.standard_normal(u.size))).astype(np.float32)
        header = dict(network="SY", station=name, channel="HHZ", sampling_rate=FS, starttime=obspy.UTCDateTime(START))
        obspy.Trace(u, header).write(os.path.join(out, "raw", name + ".mseed"), format="MSEED", encoding="FLOAT32")
    with open(os.path.join(out, "stations.txt"), "w") as fh:
        fh.write("network station longitude latitude elevation\n")
        fh.writelines("SY %s %.6f %.6f 0\n" % (name, *p) for name, p in zip(names, zip(*lonlat(*xy.T))))
    write_true_model(os.path.join(out, "true_model.csv"))
    say("written to %s in %.0f s: raw/, stations.txt and true_model.csv" % (out, time.time() - t0))


def write_true_model(path):
    x, z = np.arange(-8, 8.01, 0.25), np.r_[np.arange(0, 1, 0.1), np.arange(1, 3.01, 0.25)]
    p = np.stack(np.meshgrid(x, x, z, indexing="ij")).reshape(3, -1)
    table = np.c_[(*lonlat(*p[:2]), p[2], M.vs(*p))]
    np.savetxt(path, table, fmt="%.6f,%.6f,%.3f,%.4f", header="lon,lat,depth_km,vs_kms", comments="")
