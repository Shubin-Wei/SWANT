"""Check of the azimuths of the horizontal channels (swant orient; data.wave: love, after swant clean).

An instrument whose north axis points theta degrees clockwise of the azimuth it was given records the horizontal motion
u = n + i e as H = u exp(-i theta).  Long waves move neighbouring stations alike, and the mean product of two records,

  A_ij = <H_j conj(H_i)> = exp(i (theta_i - theta_j)) sum over the waves of |a|^2 cos(k.d),

has the angle between the two instruments whatever the waves are and wherever they come from: the horizontal motion of a
plane wave is along one line, the same at both stations.  (Grigoli et al. 2012 find the relative angles of
neighbouring sensors from the complex records.)  For waves from all sides the sum is J0(k r), positive up to 0.38
wavelengths.  Nothing here depends on the sense of the elliptical motion of Rayleigh waves, which soft ground reverses.

A record with the two channels exchanged or one of them reversed is conj(u) times a constant: then <H_j H_i>, without the
conjugate, is the larger product; between two sound instruments it never is.

The steps, band by band (half octaves from the frequency at which the longest pair reaches into the first lobe of J0):
  1. products of the segments, each record scaled to unit energy in the band and segment: every segment has one vote;
  2. the wavenumber k and the size g for which g J0(k r) fits the real parts best, most instruments being right;
  3. Z_ij = sum over the bands of g J0(k r) A_ij / variance, over the pairs with k r < 2.4;
  4. the angles that maximise sum of Re[Z_ij exp(-i (theta_i - theta_j))], by repeated substitution;
  5. the zero is the direction most instruments share: a turn of the whole array cannot be seen.
The error of an angle is the jackknife standard error over PARTS parts of the records and over the bands (turns).

Results in OUTPUT/5_orientation/data (the figure in OUTPUT/5_orientation/figures):
  orientation.csv   a row per station: turn_deg, clockwise, to be added to the azimuths the station was given, and error_deg;
                    neighbours_deg, the median turn of its NEIGHBOURS nearest stations; coherence (0-1), its agreement with
                    the other stations; uneven (0-1): near 1 one of its channels is dead; check: what needs a look, empty
                    when nothing does (turned; turned like its neighbours: more likely a local source of
                    noise, the ground or one field party than one instrument; reversed: channels exchanged or one of them of the wrong sign, one channel
                    weak or dead, too few stations near)
  bands.csv         a row per band: the wavelength found, the pairs used, g
  products.h5       the products of the pairs, turned back by the angles, against distance over wavelength
"""

import h5py
import numpy as np
from scipy.fft import fft, fftfreq, next_fast_len
from scipy.special import j0

from . import config as C
from . import resources
from .clean import load_day
from .correlate import cleaned
from .geo import geodesic_km
from .step import Step
from .steps import STEPS

FOLDER = STEPS["orient"].folder
FIRST_ZERO = 2.405  # of J0
PERIODS = 10  # of the lowest frequency in a segment
PARTS = 8  # of the records, for the errors
SEGMENTS = 64  # transformed at a time
SWEEPS = 200
LISTED_DEG = 10.0  # a smaller turn mixes less than 3 % of the energy of one horizontal wave into the other
WEAK = 0.5  # uneven: the weak channel has less than a third of the amplitude of the other
NEIGHBOURS = 4


def half_octaves(r, fastest, limits):
    """Bands of half an octave inside limits (Hz): from the frequency at which the longest pair is within the first lobe
    of J0 for waves of the velocity `fastest`, up to that at which half the stations have a neighbour there."""
    lobe = FIRST_ZERO / (2 * np.pi)  # wavelengths
    lo = max(lobe * fastest / r.max(), limits[0])
    hi = min(lobe * fastest / np.median(np.sort(r, axis=1)[:, 1]), limits[1])
    return [(lo * 2 ** (i / 2), lo * 2 ** ((i + 1) / 2)) for i in range(max(1, int(2 * np.log2(hi / lo))))]


def products(days, n_days, m, segment_s, bands):
    """days: iterator of (which of the m stations, x [station, 2, sample] (north, east), ok [station, sample], fs), one
    for each of n_days -> A, B [part, band, m, m] summed over the segments of each part of the records, and the
    numbers of segments [part, m, m]."""
    A, B = (np.zeros((PARTS, len(bands), m, m), complex) for _ in range(2))
    count = np.zeros((PARTS, m, m))
    for d, (which, x, ok, fs) in enumerate(days):
        n = next_fast_len(int(round(segment_s * fs)))
        f = np.abs(fftfreq(n, 1 / fs))
        bins = [np.flatnonzero((f >= lo) & (f < hi)) for lo, hi in bands]
        starts = np.arange(0, x.shape[2] - n + 1, n // 2)
        parts = (PARTS * (d + np.arange(len(starts)) / len(starts)) / n_days).astype(int)
        at, taper = np.ix_(which, which), np.hanning(n).astype(np.float32)
        for part in np.unique(parts):
            for group in np.array_split(starts[parts == part], -(-(parts == part).sum() // SEGMENTS)):
                pick = group[:, None] + np.arange(n)
                good = ok[:, pick].all(axis=2)  # [station, segment]
                h = x[:, 0][:, pick] + 1j * x[:, 1][:, pick]
                H = fft((h - h.mean(axis=2, keepdims=True)) * taper, axis=2)
                count[part][at] += good.astype(float) @ good.T
                for b, q in enumerate(bins):
                    u = H[:, :, q]
                    energy = np.sqrt((np.abs(u) ** 2).sum(axis=2))
                    scale = np.where(good & (energy > 0), 1 / np.where(energy > 0, energy, 1), 0)[:, :, None]
                    u, mirrored = ((v * scale).reshape(len(which), -1) for v in (u, H[:, :, -q % n]))
                    A[part, b][at] += u.conj() @ u.T
                    B[part, b][at] += u @ mirrored.T
    return A, B, count


def fit_lobe(real, r, velocities, f):
    """k (rad/km) and g for which g J0(k r) fits the real parts of the products of pairs r apart best; velocities:
    (slowest, fastest) (km/s), the fastest doubled for body waves."""
    k = 2 * np.pi * f / np.geomspace(velocities[0], 2 * velocities[1], 200)
    J = j0(np.outer(k, r))
    size = (J**2).sum(axis=1)
    best = np.argmax(J @ real / np.sqrt(size))
    return k[best], max(0.0, (J[best] @ real) / size[best])


def weights(A, B, count, r, bands, velocities):
    """Weights [band, station, station] of the products of all days: their size g J0(k r) over their variance, where k r
    is below the first zero of J0; and for every band (wavelength [km], pairs, g)."""
    n = np.maximum(count, 1)
    pairs = np.triu(count > 0, 1)
    out, about = np.zeros(A.shape), []
    for w, a, b, (lo, hi) in zip(out, A, B, bands):
        k, g = fit_lobe((a / n).real[pairs], r[pairs], velocities, np.sqrt(lo * hi))
        near = pairs & (k * r < FIRST_ZERO)
        variance = np.mean(np.abs(b / n)[pairs] ** 2)  # without the conjugate: only noise between sound instruments
        w[near | near.T] = g * j0(k * r)[near | near.T] / variance
        about.append((2 * np.pi / k, int(near.sum()), g))
    return out, about


def angles(Z, W):
    """The instruments from the weighted products -> (theta [rad], coherence, uneven, reversed).

    Every record is taken as H = a u + b conj(u), u the motion as the other stations have it: b = 0 for a sound
    instrument, a = 0 for a reversed one, |a| = |b| when one of its channels is dead.  The angle is that of the larger
    term, uneven (0-1) the smaller over the larger.  The products of H with conj(u) and with u are
    a + b <uu> and a <uu> + b, with <uu> = 0 for waves from all sides; its value here is the median of the stations."""
    size = np.sqrt(np.maximum(np.abs(Z).sum(axis=1), 1e-300))
    z = np.exp(1j * np.angle(np.linalg.eigh(Z / size / size[:, None])[1][:, -1]))
    hand = np.zeros(len(Z), bool)  # reversed
    for _ in range(SWEEPS):
        same = Z @ np.array([z * ~hand, z * hand]).T  # with the sound, with the reversed stations
        other = np.conj(W @ np.array([z * ~hand, z * hand]).T)
        s, m = same[:, 0] + other[:, 1], other[:, 0] + same[:, 1]
        sound = np.abs(m) < np.abs(s)
        q = m[sound] / s[sound]
        q = np.median(q.real) + 1j * np.median(q.imag) if sound.any() else 0
        a, b = s - np.conj(q) * m, m - q * s
        last, last_hand = z, hand
        hand = np.abs(b) > np.abs(a)
        c = np.where(hand, m, s)  # for a sound one a = s whatever <uu> is; b = m for a reversed one
        z = np.where(c == 0, last, c / np.maximum(np.abs(c), 1e-300))
        if np.array_equal(hand, last_hand) and np.abs(z - last).max() < 1e-9:
            break
    a, b = np.abs(a), np.abs(b)
    coherence = np.maximum(np.abs(s), np.abs(m)) / np.maximum(np.abs(Z).sum(axis=1), 1e-300)
    return np.angle(z), coherence, np.minimum(a, b) / np.maximum(np.maximum(a, b), 1e-300), hand


def wrap(a):
    """Angles (rad) to -pi..pi."""
    return np.angle(np.exp(1j * a))


def zero(theta):
    """The angle nearest to all: the circular median; NaN of none."""
    if not theta.size:
        return np.nan
    return theta[np.argmin([np.abs(wrap(theta - t)).sum() for t in theta])]


def turns(A, B, count, r, bands, velocities):
    """Products [part, band, station, station] -> (turn [deg], error [deg], coherence, uneven, reversed, about the bands).
    Errors: the delete-one jackknife over the parts and that over the bands, their squares added.  The second shows what
    repeats in time: a local source or unlike ground turns the motion by angles that change with the frequency."""
    whole = [v.sum(axis=0) for v in (A, B, count)]
    weight, about = weights(*whole, r, bands, velocities)

    def solve(a, b, n, use=slice(None)):
        Z, W = ((weight[use] * v[use]).sum(axis=0) / np.maximum(n, 1) for v in (a, b))
        theta, coherence, uneven, hand = angles(Z, W)
        theta = np.where(np.abs(Z).sum(axis=1) > 0, theta, np.nan)  # NaN: no station near enough
        return wrap(theta - zero(theta[np.isfinite(theta) & ~hand])), coherence, uneven, hand

    theta, coherence, uneven, hand = solve(*whole)
    in_time = [solve(*(w - v[p] for w, v in zip(whole, (A, B, count))))[0] for p in range(len(A))]
    in_band = [solve(*whole, np.arange(len(bands)) != b)[0] for b in range(len(bands))] if len(bands) > 1 else []
    variance = sum(
        (len(got) - 1) / len(got) * np.sum(wrap(np.array(got) - theta) ** 2, axis=0)
        for got in (in_time, in_band)
        if got
    )
    return np.degrees(theta), np.degrees(np.sqrt(variance)), coherence, uneven, hand, about


def neighbours(turn, r):
    """The median turn of the NEIGHBOURS nearest stations of each, of those that have one."""
    known = np.flatnonzero(np.isfinite(turn))
    near = known[np.argsort(r[:, known], axis=1)]
    return np.degrees([zero(np.radians(turn[q[q != k][:NEIGHBOURS]])) for k, q in enumerate(near)])


def judge(turn, error, around, uneven, hand):
    """What needs a look, per station ("": nothing); around: the median turn of its neighbours."""
    out = np.full(len(turn), "", dtype="U32")
    turned = (np.abs(turn) > LISTED_DEG) & (np.abs(turn) > 2 * error)
    alike = np.abs(np.degrees(wrap(np.radians(turn - around)))) < LISTED_DEG
    out[turned] = np.where(alike, "turned like its neighbours", "turned")[turned]
    out[hand] = "reversed"
    out[uneven > WEAK] = "one channel weak or dead"
    out[np.isnan(error)] = "too few stations near"  # none, or in one band only
    return out


def _days(files, names, say):
    for n, path in enumerate(files, 1):
        say("  day %d of %d" % (n, len(files)))
        have, x, ok, attrs = load_day(path, names)
        yield np.searchsorted(names, have), x, ok, float(attrs["fs"])


def run(cfg):
    if cfg["data"]["wave"] != "love" or cfg["correlations"]["folder"]:
        raise C.ConfigError("swant orient checks the horizontal records that swant clean has cleaned: data.wave: love")
    files, names, coords, fs = cleaned(cfg)
    names = np.array(names)
    lon, lat = (np.array([coords[n][k] for n in names]) for k in ("lon", "lat"))
    r = geodesic_km(lon[:, None], lat[:, None], lon[None], lat[None])[0]
    with h5py.File(files[0], "r") as h:
        flat = h.attrs["prefilter_hz"][:2] if len(h.attrs["prefilter_hz"]) else (0.0, 0.4 * fs)
    velocities = [float(v) for v in cfg["data"]["velocity_range_kms"]]
    with Step(cfg, FOLDER, ["data", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        resources.limit_threads(n_cores)
        step.say("cores: %d (%s)" % (n_cores, how))
        bands = half_octaves(r, velocities[1], flat)
        step.derive("bands_hz", [[float("%.3g" % f) for f in b] for b in bands], "pairs inside the first lobe of J0")
        segment = step.derive("segment_s", round(PERIODS / bands[0][0], 1), "%d periods of the lowest band" % PERIODS)
        A, B, count = products(_days(files, names, step.say), len(files), len(names), segment, bands)
        turn, error, coherence, uneven, hand, about = turns(A, B, count, r, bands, velocities)
        around = neighbours(turn, r)
        check = judge(turn, error, around, uneven, hand)
        with open(step.path("orientation.csv"), "w") as fh:
            fh.write("station,lon,lat,turn_deg,error_deg,neighbours_deg,coherence,uneven,check\n")
            for row in zip(names, lon, lat, turn, error, around, coherence, uneven, check):
                fh.write("%s,%.6f,%.6f,%.1f,%.1f,%.1f,%.3f,%.3f,%s\n" % row)
        with open(step.path("bands.csv"), "w") as fh:
            fh.write("fmin_hz,fmax_hz,wavelength_km,pairs,g\n")
            for b, q in zip(bands, about):
                fh.write("%.4g,%.4g,%.4g,%d,%.4f\n" % (*b, *q))
        i, j = np.triu_indices(len(names), 1)
        z = np.exp(1j * np.radians(turn))
        back = A.sum(axis=0)[:, i, j] * z[i].conj() * z[j] / np.maximum(count.sum(axis=0)[i, j], 1)
        with h5py.File(step.path("products.h5"), "w") as h:
            h["r_over_wavelength"] = (r[i, j] / np.array([q[0] for q in about])[:, None]).astype(np.float32)
            h["product"] = back.real.astype(np.float32)
        if np.isfinite(error).any():
            step.say("a turn of all stations together cannot be seen here; the errors are median %.1f, at most %.1f degrees"
                     % (np.nanmedian(error), np.nanmax(error)))  # fmt: skip
        for what in np.unique(check[check != ""]):
            step.say("WARNING: %s: %s" % (what, ", ".join(
                "%s (%+.0f)" % (n, t) if what.startswith("turned") else n for n, t in zip(names[check == what], turn[check == what])
            )))  # fmt: skip
        step.number("stations", len(names))
        step.number("stations that need a look", int((check != "").sum()))
        step.draw()
