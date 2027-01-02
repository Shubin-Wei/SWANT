"""Local sources of the noise inside or beside the array, from the stacked correlations (swant sources; vertical
component, Rayleigh waves): matched-field processing (Corciulo et al. 2012; Sergeant et al. 2020; Zhang et al. 2022).

A source at the distances D_i, D_j from two stations gives their correlation the spectrum exp(-i k (D_j - D_i)),
k = 2 pi f / c.  How well the correlations C_ij fit a source at a trial point (the Bartlett processor, phases only) is

    B = sum Re[C_ij exp(i k (D_j - D_i))] / sum |C_ij|     over the pairs and the frequencies of a band,

1 for a single source in a uniform medium.  With plane waves in the place of the trial point it is beamforming, the
measure of the sources far away.  For every band:

  1. B over a grid of trial points and over the azimuths of plane waves.  The best point inside the array (the convex
     hull of the stations) and the best point beside it are each compared with their rivals: the plane waves and all
     points not on their side.  Beside: outside, but so near that the wave fronts are bent across the array and a plane
     wave from there fits less than half as well; farther points count as distant.  Points of the same focal spot (3)
     are not rivals;
  2. a point is a source when this ratio exceeds its limit, the largest of TRIALS synthetic sets of correlations without
     a local source (a Monte Carlo test, wrong in about one of TRIALS + 1): distant noise, as strong from every azimuth
     as B of the plane waves says, crossing a random medium, with the errors of the late lags.  The medium bends the
     plane waves, which can then fit a point better than a plane wave; its velocities scatter as much between the paths
     as the measured ones; its correlation length, not known, is drawn between a wavelength and half the aperture;
  3. the focal spot: where a single source at that point has B above one half.  When it reaches the edge of the grid the
     distance is not resolved and only the direction is given;
  4. the contribution of the source is subtracted and the search repeated, so that its side lobes are not taken for
     other sources (CLEAN based on the coherence with the source, Sijtsma 2007).

A stack cannot tell a source from a scatterer.  The paths a source disturbs are those it reaches more than a quarter
period before the direct wave: it lies outside their stationary-phase zone (Snieder 2004) and does not add to that wave.

Bands: wavelengths from twice the smallest station spacing (no spatial aliasing) to the width of the array (Rost &
Thomas 2002), in the direction where it is narrowest: a straight line cannot tell its two sides apart and has no band.

Results in OUTPUT/5_sources/data (the figure in its figures/):
  bands.csv           a row per band: the best points inside and beside the array, their ratios and limits, the plane
                      waves (their azimuth is empty for one-sided correlations, which do not tell it from the opposite)
  sources.csv         a row per source; lon, lat and distance are empty when only the direction is known
  affected_paths.csv  the paths each source disturbs, and by how much its wave precedes the direct one
  maps.h5             B on the grid and against the azimuth for every band, the focal spots, the ratios of the trials
"""

import csv
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event, Thread
from typing import NamedTuple

import h5py
import numpy as np
from scipy.ndimage import gaussian_filter, label, map_coordinates
from scipy.special import j0
from threadpoolctl import threadpool_limits

from . import config as C
from . import geo, resources
from .dispersion import accepted
from .periods import by_period, told_band
from .step import Step, need
from .steps import STEPS

FOLDER = STEPS["sources"].folder
TRIALS = 99
MOST = 3  # sources given per band
PER_WAVELENGTH = 8  # trial points per shortest wavelength: a focal spot is at least half a wavelength wide
CHUNK = 2048  # trial points at a time
PROGRESS_S = 60


class Band(NamedTuple):
    freqs: np.ndarray
    k: np.ndarray  # wavenumbers (rad/km)

    @property
    def wavelength(self):
        """At the middle of the band (km)."""
        return 2 * np.pi / float(np.median(self.k))


def extent(xy):
    """Extent (km) of the points xy [n, 2] in the directions where it is smallest and largest."""
    a = np.radians(np.arange(180))
    across = np.ptp(xy @ np.array([np.sin(a), np.cos(a)]), axis=0)
    return float(across.min()), float(across.max())


def split_bands(freqs, c, spacing, narrow, aperture):
    """The frequencies whose wavelength c / f lies between 2 x spacing and narrow (km), in bands of about an octave ->
    list of Band.  Within a band they are close enough for the delays within the array, up to aperture / c."""
    wavelength = c / freqs
    use = freqs[(wavelength >= 2 * spacing) & (wavelength <= narrow)]
    if use.size < 2:
        return []
    edges = np.geomspace(use[0], use[-1], max(1, round(np.log2(use[-1] / use[0]))) + 1)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        f = np.linspace(lo, hi, int(np.ceil((hi - lo) * 2 * aperture / np.interp(lo, freqs, c))) + 1)
        out.append(Band(f, 2 * np.pi * f / np.interp(f, freqs, c)))
    return out


def plane_paths(xy, azimuth):
    """Distances [azimuth, station] a plane wave from azimuth (degrees) has still to go to the stations xy (km)."""
    a = np.radians(azimuth)
    return -np.c_[np.sin(a), np.cos(a)] @ xy.T


def point_paths(xy, points):
    return np.hypot(*(points[:, None] - xy).transpose(2, 0, 1))


def grid_half(band, aperture):
    return int(np.ceil(aperture / (2 * np.pi / band.k.max() / PER_WAVELENGTH)))


@contextmanager
def band_progress(say):
    """Report even while a single grid search or Monte Carlo block is still running."""
    start = time.monotonic()
    stop = Event()
    status = "preparing spectra and grid"

    def update(text):
        nonlocal status
        status = text

    def report():
        while not stop.wait(PROGRESS_S):
            say("  %s, elapsed %.1f s" % (status, time.monotonic() - start))

    thread = Thread(target=report)
    thread.start()
    try:
        yield update
    finally:
        stop.set()
        thread.join()


class Search:
    """The trial points and plane waves of one band, for the stations xy [n, 2] (km, centred on 0)."""

    def __init__(self, xy, band, aperture, workers=1):
        from .plotting.maps import hull_ring, inside_polygon

        self.xy, self.band, self.workers = xy, band, workers
        step = 2 * np.pi / band.k.max() / PER_WAVELENGTH
        half = grid_half(band, aperture)
        self.axis = np.arange(-half, half + 1) * step
        self.points = np.stack(np.meshgrid(self.axis, self.axis), axis=-1).reshape(-1, 2)  # x fastest
        n = int(np.ceil(np.pi * aperture / step))  # the same sampling along the edge of the array
        self.azimuth = np.arange(n) * 360.0 / n
        self.paths = np.r_[point_paths(xy, self.points), plane_paths(xy, self.azimuth)]
        self.inside = inside_polygon(*self.points.T, hull_ring(*xy.T))
        self.beside = ~self.inside & (self._plane_fit() < 0.5)

    def _plane_fit(self):
        """B [point] of the plane wave from the direction of each trial point when a source is there: near 1, the array
        cannot tell the source from a distant one."""
        out = np.zeros(len(self.points))
        towards = np.degrees(np.arctan2(*self.points.T))
        for first in range(0, len(out), CHUNK):
            part = slice(first, first + CHUNK)
            bent = self.paths[: len(out)][part] - plane_paths(self.xy, towards[part])
            for k in self.band.k:
                out[part] += np.abs(np.exp(1j * k * bent).mean(axis=1)) ** 2 / len(self.band.k)
        return out

    def _over_grid(self, value, sets):
        """value(wave [point, station], frequency index) [set, point], summed over the frequencies, for all paths."""

        def part(first):
            out = np.zeros((sets, len(self.paths[first : first + CHUNK])))
            for n, k in enumerate(self.band.k):
                out += value(np.exp(1j * (k * self.paths[first : first + CHUNK]).astype(np.float32)), n)
            return out

        with threadpool_limits(1, "blas"), ThreadPoolExecutor(self.workers) as ex:
            return np.concatenate(list(ex.map(part, range(0, len(self.paths), CHUNK))), axis=1)

    def fit(self, M):
        """B of the trial points and of the plane waves, [set, point] and [set, azimuth], for the correlation spectra
        M [set, frequency, i, j], Hermitian with a zero diagonal."""
        M = M.astype(np.complex64)

        def value(wave, n):
            y = [wave.conj() @ m[n] for m in M]
            return [np.einsum("ij,ij->i", v.real, wave.real) - np.einsum("ij,ij->i", v.imag, wave.imag) for v in y]

        B = self._over_grid(value, len(M)) / np.abs(M).sum(axis=(1, 2, 3))[:, None]
        return np.split(B, [len(self.points)], axis=1)

    def spots(self, at):
        """B [set, point] of a single source at each of the trial points at (indices)."""
        n = len(self.xy)

        def value(wave, k):
            return np.abs(wave.conj() @ np.exp(1j * self.band.k[k] * self.paths[at]).T.astype(np.complex64)).T ** 2 - n

        return self._over_grid(value, len(at))[:, : len(self.points)] / (len(self.band.k) * n * (n - 1))

    def best(self, m, p, free=True):
        """The best point inside and the best point beside the array, among the points free, for the B of fit ->
        (indices, B there, ratios of B there to the best of the rivals), each [set, 2]."""
        at = np.stack([np.where(side & free, m, -np.inf).argmax(axis=1) for side in (self.inside, self.beside)], axis=1)
        b = np.take_along_axis(m, at, axis=1)
        ratio = np.empty(at.shape)
        for q, own in enumerate((self.inside, self.beside)):
            for s, spot in enumerate(self.spots(at[:, q])):
                other = m[s, ~own & free & (spot < 0.5)].max(initial=0.0)
                ratio[s, q] = b[s, q] / max(other, p[s].max())
        return at, b, ratio


def as_matrix(spectra, i, j, n):
    """Correlation spectra [..., pair, frequency] of the pairs i, j of n stations -> [..., frequency, n, n], Hermitian."""
    M = np.zeros((*spectra.shape[:-2], spectra.shape[-1], n, n), np.complex64)
    M[..., i, j] = np.swapaxes(spectra, -1, -2)
    M[..., j, i] = M[..., i, j].conj()
    return M


def remove(M, wave):
    """Take the part of the correlation spectra M [frequency, i, j] that is coherent with a source off M (in place).

    wave [frequency, station]: its trial signal exp(-i k D).  The part is P h* h' without the diagonal, h the signal as
    the stations have it, bent and scaled by the medium: from M wave* = P (h' wave*) h - P |h|^2 wave by iteration."""
    n = wave.shape[1]
    for m, a in zip(M, wave):
        seen = m.T @ a  # sum over i of C_ij a_i
        P = (a.conj() @ seen).real / (n * (n - 1))
        if P <= 0:
            continue
        h = a
        for _ in range(20):
            h = (seen / P + np.abs(h) ** 2 * a) / (h.conj() @ a)
        part = P * np.outer(h.conj(), h)
        np.fill_diagonal(part, 0)
        m -= part


def find(search, M, limits, floors):
    """The sources in the correlation spectra M [frequency, i, j], Hermitian, which are changed -> (B [point], B
    [azimuth], (Search.best of M), list of (index of the point, ratio, focal spot)).

    limits, floors [2]: the largest ratios and B, inside and beside the array, without a source.  After the first source
    B has to exceed them too: with the strongest source gone little is left to compare with, and the ratio alone would
    name what its subtraction left."""
    free, found, first = np.ones(len(search.points), bool), [], None
    while True:
        m, p = search.fit(M[None])
        at, b, ratio = (v[0] for v in search.best(m, p, free))
        first = first or (m[0], p[0], (at, b, ratio))
        above = np.flatnonzero((ratio > limits) & ((b > floors) | (not found)))
        if not above.size or len(found) == MOST:
            return *first, found
        q = at[above[0]]
        spot = search.spots(np.array([q]))[0]
        found.append((q, float(ratio[above[0]]), spot))
        # nor are two sources less than half a wavelength apart told from one
        free &= (spot < 0.5) & (np.hypot(*(search.points - search.points[q]).T) > np.pi / search.band.k.min())
        remove(M, np.exp(-1j * np.outer(search.band.k, search.paths[q])))


def without_source(search, i, j, energy, scatter, signal, noise, aperture, rng):
    """Correlation spectra [pair, frequency] of distant noise in a random medium, with errors: signal x that of a uniform
    medium, for even noise J0(kr), plus random errors of rms noise.  energy: of the noise against search.azimuth.

    Plane waves from all azimuths, delayed along straight rays by a slowness with a Gaussian correlation length between a
    wavelength and half the aperture; its size makes the mean slownesses of the paths between the stations scatter
    by scatter (relative standard deviation)."""
    xy, k = search.xy, search.band.k
    reach = 1.5 * aperture  # of the medium around the centre: the stations and as much again in front of them
    length = np.exp(rng.uniform(np.log(min(search.band.wavelength, aperture / 4)), np.log(aperture / 2)))
    n = int(np.ceil(reach / (length / 4)))
    field = gaussian_filter(rng.standard_normal((2 * n + 1,) * 2), 4 / np.sqrt(2), mode="wrap")
    # the correlation is exp(-(d / length)^2): the variance of the means along the paths measured (at least two
    # wavelengths long), less that of their common mean, which is not seen as scatter
    r = np.hypot(*(xy[i] - xy[j]).T)
    long = np.flatnonzero(r >= min(2 * search.band.wavelength, np.median(r)))
    u = (np.arange(50) + 0.5) / 50
    own = 2 * np.mean((1 - u) * np.exp(-((r[long, None] * u / length) ** 2)), axis=1).mean()
    a, b = rng.choice(long, (2, 2000))
    a, b = (xy[i[q]] + rng.random((2000, 1)) * (xy[j[q]] - xy[i[q]]) for q in (a, b))
    common = np.mean(np.exp(-np.sum((a - b) ** 2, axis=1) / length**2))
    field *= scatter / np.sqrt(own - common) / field.std()
    azimuth = np.linspace(0, 360, int(np.ceil(k.max() * aperture)) * 2 + 60, endpoint=False)  # enough for J0(kr)
    share = np.interp(azimuth, search.azimuth, energy, period=360)
    share /= share.sum()
    s = (np.arange(int(np.ceil(reach / (length / 2)))) + 0.5) * length / 2
    a = np.radians(azimuth)
    towards = np.c_[np.sin(a), np.cos(a)]
    at = xy[None, :, None] + s[:, None] * towards[:, None, None]  # [azimuth, station, step, 2]
    delay = map_coordinates(field, at[..., ::-1].transpose(3, 0, 1, 2) / (length / 4) + n, order=1).sum(-1) * length / 2
    paths = plane_paths(xy, azimuth) + delay
    S = np.empty((len(i), len(k)), complex)
    for q, kq in enumerate(k):
        wave = np.exp(-1j * kq * paths)
        S[:, q] = ((share[:, None] * wave.conj()).T @ wave)[i, j]
    error = rng.standard_normal((2, *S.shape))
    return signal * S + noise * np.sqrt(0.5) * (error[0] + 1j * error[1])


def trials(search, i, j, energy, scatter, signal, noise, aperture, seed=0, progress=None):
    """The ratios and B [TRIALS, 2] of Search.best for correlations without a local source."""
    out, done = [], 0
    if progress is not None:
        progress("Monte Carlo trials: 0 / %d" % TRIALS)
    for block in np.array_split(np.random.SeedSequence(seed).spawn(TRIALS), 10):
        with threadpool_limits(1, "blas"), ThreadPoolExecutor(search.workers) as ex:
            args = search, i, j, energy, scatter, signal, noise, aperture
            S = list(ex.map(lambda q: without_source(*args, np.random.default_rng(q)), block))
        out.append(search.best(*search.fit(as_matrix(np.array(S), i, j, len(search.xy))))[1:])
        done += len(block)
        if progress is not None:
            progress("Monte Carlo trials: %d / %d" % (done, TRIALS))
    b, ratio = (np.concatenate(v) for v in zip(*out))
    return ratio, b


def signal_and_noise(S, late, k, dist):
    """Rms of the even noise and of the errors in the spectra S [pair, frequency]: the errors from the late lags."""
    noise = np.mean(np.abs(late) ** 2)
    signal = max(0.0, np.mean(np.abs(S) ** 2) - noise) / np.mean(j0(k * dist[:, None]) ** 2)
    return np.sqrt(signal), np.sqrt(noise)


def lead(path, dist, i, j):
    """By how much (km) the wave of a source precedes the direct wave between the stations i and j, dist apart: the path
    difference it lacks, for its distances path [station].  0: the source is in line with them, beyond one of them."""
    return dist - np.abs(path[j] - path[i])


def velocity_factor(S, i, j, k, path):
    """The factor on the velocity, within 10 %, with which a source at the distances path [station] fits S best."""
    factors = np.arange(90, 111) / 100
    fits = [np.sum(S * np.exp(1j * np.outer(path[j] - path[i], k / v))).real for v in factors]
    return float(factors[np.argmax(fits)])


def focal_spot(search, q, response):
    """Length and width (km) of the focal spot around the point q, and whether it lies within the grid."""
    n = len(search.axis)
    parts, _ = label(response.reshape(n, n) > 0.5)
    spot = parts == parts.flat[q]
    step = search.axis[1] - search.axis[0]
    short, long = extent(search.points[spot.ravel()])
    return long + step, short + step, not (spot[[0, -1]].any() or spot[:, [0, -1]].any())


def mean_velocity(path):
    """Frequencies (Hz) and phase velocities (km/s) of median_vs_reference.csv: the median of the accepted pairs, and
    the reference where fewer than 10 were accepted."""
    t = np.genfromtxt(path, delimiter=",", names=True)
    c = np.where(t["pairs_c"] >= 10, t["median_c_kms"], t["c_ref_kms"])
    return t["frequency_hz"][np.isfinite(c)], c[np.isfinite(c)]


def path_scatter(path):
    """Frequencies and relative scatter of the accepted phase velocities of measurements.h5 about their median
    (standard deviation)."""
    with h5py.File(path, "r") as h:
        c, f = np.where(accepted(h["reason"][:], h["c"][:]), h["c"][:], np.nan), h["freqs"][:]
    some = np.isfinite(c).any(axis=0)
    c = c[:, some]
    return f[some], np.nanstd(c / np.nanmedian(c, axis=0), axis=0)


class Data(NamedTuple):
    """The pairs with data of the stack and their stations, xy (km) around the middle (lon, lat) of the array."""

    lag: np.ndarray
    ccf: np.ndarray
    i: np.ndarray
    j: np.ndarray
    names: np.ndarray
    lon: np.ndarray
    lat: np.ndarray
    xy: np.ndarray
    middle: tuple
    one_sided: bool = False  # both signs of lag hold the same samples

    @property
    def dist(self):
        return np.hypot(*(self.xy[self.i] - self.xy[self.j]).T)


def read_stack(path):
    with h5py.File(path, "r") as h:
        use = h["count"][:] > 0
        ccf, fs = h["ccf"][use].astype(np.float64), float(h.attrs["fs"])
        one_sided = bool(h.attrs.get("one_sided", False))
        names = np.r_[h["sta1"][use], h["sta2"][use]].astype(str)
        lon, lat = (np.r_[h[k + "1"][use], h[k + "2"][use]] for k in ("lon", "lat"))
    names, first, index = np.unique(names, return_index=True, return_inverse=True)
    lon, lat, half = lon[first], lat[first], ccf.shape[1] // 2
    middle = float(lon.min() + lon.max()) / 2, float(lat.min() + lat.max()) / 2
    xy = np.c_[geo.local_xy_km(lon, lat, middle[1], middle[0])]
    return Data(np.arange(-half, half + 1) / fs, ccf, *index.reshape(2, -1), names, lon, lat, xy, middle, one_sided)


def array_bands(data, freqs, c):
    narrow, _ = extent(data.xy)
    spacing = float(geo.nearest_neighbour_km(data.lon, data.lat).min())
    bands = split_bands(freqs, c, spacing, narrow, data.dist.max())
    if not bands:
        raise C.ConfigError(
            "swant sources: the wavelengths measured by swant disp, %.3g-%.3g km, are not between twice the smallest "
            "station spacing (%.3g km) and the width of the array where it is narrowest (%.3g km): sources "
            "cannot be located (stations along a nearly straight line cannot tell its two sides apart)"
            % ((c / freqs).min(), (c / freqs).max(), spacing, narrow)
        )
    return bands


BANDS = (
    "band,fmin_hz,fmax_hz,wavelength_km,path_scatter,noise_to_signal,b_inside,b_beside,b_plane,plane_azimuth_deg,"
    "ratio_inside,limit_inside,ratio_beside,limit_beside,sources"
)
SOURCES = (
    "source,band,fmin_hz,fmax_hz,place,lon,lat,x_km,y_km,azimuth_deg,distance_km,b,ratio,limit,spot_length_km,"
    "spot_width_km,velocity_factor,paths,paths_affected"
)
PATHS = "source,sta1,sta2,dist_km,azimuth_deg,lead_s,lead_periods"


def write(path, header, rows):
    with open(path, "w" if header else "a", newline="") as fh:
        if header:
            fh.write(header + "\n")
        text = lambda v: ("" if np.isnan(v) else "%.8g" % v) if isinstance(v, float) else v  # noqa: E731
        csv.writer(fh, lineterminator="\n").writerows([[text(v) for v in row] for row in rows])


def run(cfg):
    if cfg["data"]["wave"] == "love":
        raise C.ConfigError(
            "swant sources works with Rayleigh waves only: to locate a source of Love waves the horizontal components "
            "are turned across the direction from every trial point (Gal et al. 2018), and the stack holds only those "
            "across the paths"
        )
    if cfg["data"]["array"] == "line":
        raise C.ConfigError(
            "swant sources needs an areal array (data.array: areal): stations along a line cannot tell a source on one "
            "side of it from one on the other"
        )
    data = read_stack(need(cfg, "2_cc", "stack.h5"))
    freqs, c = mean_velocity(need(cfg, "3_disp", "median_vs_reference.csv"))
    spread = path_scatter(need(cfg, "3_disp", "measurements.h5"))
    bands = array_bands(data, freqs, c)
    with Step(cfg, FOLDER, ["data", "disp", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        step.say("%d stations, %d pairs, aperture %.3g km" % (len(data.xy), len(data.i), data.dist.max()))
        rule = "wavelengths from 2 x the smallest station spacing to the narrowest width, measured by swant disp"
        step.derive("bands_hz", [[float("%.4g" % f) for f in b.freqs[[0, -1]]] for b in bands], rule)
        step.constant("trials", TRIALS, "Monte Carlo test: false alarm in one of TRIALS + 1")
        slowest = data.dist / float(cfg["data"]["velocity_range_kms"][0]) + 2 / freqs[0]
        late = np.abs(data.lag) > np.minimum(slowest, 0.85 * data.lag[-1])[:, None]  # as disp_pairs.branch_snr
        tables = [
            (step.path(name), header)
            for name, header in (("bands.csv", BANDS), ("sources.csv", SOURCES), ("affected_paths.csv", PATHS))
        ]
        for path, header in tables:
            write(path, header, [])
        n_sources = 0
        with h5py.File(step.path("maps.h5"), "w") as h:
            h["lon"], h["lat"], h["xy_km"], h["station"] = data.lon, data.lat, data.xy, np.array(data.names, "S")
            h["middle_lon_lat"] = data.middle
            for n, band in enumerate(bands, 1):
                scatter = float(np.median(np.interp(band.freqs, *spread)))
                points = (2 * grid_half(band, data.dist.max()) + 1) ** 2
                step.say(
                    "band %d/%d: %.4g-%.4g Hz, wavelength %.3g km, %d grid points"
                    % (n, len(bands), *band.freqs[[0, -1]], band.wavelength, points)
                )
                with band_progress(step.say) as progress:
                    row, new, disturbed = one_band(
                        step, h.create_group("band%d" % n), data, band, late, scatter, n_cores, progress
                    )
                sources, paths = [], []
                for s, hit in zip(new, disturbed):
                    n_sources += 1
                    sources.append((n_sources, n, *s))
                    paths += [(n_sources, *path) for path in hit]
                for (path, _), rows in zip(tables, ([(n, *row)], sources, paths)):
                    write(path, None, rows)
                h.flush()
        step.number("bands", len(bands))
        step.number("local sources or scatterers", n_sources)
        if n_sources:
            step.say(
                "WARNING: local sources or scatterers (a stack cannot tell which).  On the paths they disturb "
                "(affected_paths.csv) a wave comes before the direct one, and velocities may be missing or wrong.  "
                "disp.direction_correction takes all sources for distant and does not correct this; nothing is corrected "
                "here.  See https://shubin-wei.github.io/SWANT/en/features/correlation.html"
            )
        step.draw()


def one_band(step, h, data, band, late, scatter, n_cores, progress):
    """Search one band, with its maps into the group h of maps.h5 -> (row of BANDS, rows of SOURCES, for each of them the
    rows of PATHS), without the numbers of the band and of the source."""
    i, j, dist = data.i, data.j, data.dist
    wave = np.exp(-2j * np.pi * np.outer(data.lag, band.freqs))
    S = data.ccf @ wave
    end = (data.ccf * late) @ wave * np.sqrt(data.lag.size / late.sum(axis=1))[:, None]
    signal, noise = signal_and_noise(S, end, band.k, dist)
    search = Search(data.xy, band, dist.max(), n_cores)
    M = as_matrix(S, i, j, len(data.xy))
    progress("fitting the noise direction")
    energy = np.maximum(search.fit(M[None])[1][0], 0)
    ratios, fits = trials(search, i, j, energy, scatter, signal, noise, dist.max(), progress=progress)
    progress("locating sources and affected paths")
    limits = np.maximum(1.0, ratios.max(axis=0))
    m, p, (_, b, ratio), found = find(search, M, limits, fits.max(axis=0))
    shape = (len(search.axis),) * 2
    h["frequency_hz"], h["velocity_kms"] = band.freqs, 2 * np.pi * band.freqs / band.k
    h["axis_km"], h["b"] = search.axis, m.reshape(shape).astype(np.float32)  # b [y, x]
    h["azimuth_deg"], h["b_plane"] = search.azimuth, p
    h["trial_ratios"], h["limits"] = ratios, limits
    far = float(search.azimuth[p.argmax()])
    from_far = "%.0f degrees" % far
    if data.one_sided:  # C(t) = C(-t): plane waves from opposite directions fit alike, points do not
        from_far, far = "%.0f or %.0f degrees (one-sided correlations)" % (far % 180, far % 180 + 180), np.nan
    ends = tuple(float(f) for f in band.freqs[[0, -1]])
    step.say(
        "%s, wavelength %.3g km: best point inside the array / best rival %.2f (limit %.2f), beside it %.2f "
        "(limit %.2f); plane waves strongest from %s" % (told_band(*ends, by_period(ends)), band.wavelength, ratio[0], limits[0], ratio[1], limits[1], from_far)
    )  # fmt: skip
    row = (*ends, band.wavelength, scatter, float(noise / signal) if signal else np.inf)
    row += (*(float(v) for v in b), float(p.max()), far, ratio[0], limits[0], ratio[1], limits[1], len(found))
    sources, disturbed = [], []
    for q, r, response in found:
        long, short, resolved = focal_spot(search, q, response)
        x, y = (float(v) for v in search.points[q])
        azimuth = float(np.degrees(np.arctan2(x, y)) % 360)
        inside = bool(search.inside[q])
        path = search.paths[q] if resolved else plane_paths(data.xy, np.array([azimuth]))[0]
        ahead = lead(path, dist, i, j) / band.wavelength
        used = dist >= 2 * band.wavelength
        hit = np.flatnonzero(used & (ahead > 0.25))
        factor = velocity_factor(S, i, j, band.k, search.paths[q])
        place = "inside" if inside else "beside" if resolved else "direction"
        km = geo.km_per_degree(data.middle[1])
        lon, lat = (data.middle[0] + x / km[0], data.middle[1] + y / km[1]) if resolved else (np.nan, np.nan)
        where = (x, y, azimuth, float(np.hypot(x, y))) if resolved else (np.nan, np.nan, azimuth, np.nan)
        limit = float(limits[0 if inside else 1])
        sources.append(
            (*ends, place, lon, lat, *where, float(m[q]), r, limit, long, short, factor, int(used.sum()), len(hit))
        )
        h["spot%d" % len(sources)] = response.reshape(shape).astype(np.float32)
        phi = np.degrees(np.arctan2(*(data.xy[j] - data.xy[i]).T)) % 180
        f = float(np.median(band.freqs))
        disturbed.append([(data.names[i[k]], data.names[j[k]], dist[k], phi[k], ahead[k] / f, ahead[k]) for k in hit])
        step.say(
            "  source or scatterer %s: ratio %.2f, B %.2f; focal spot %.2g x %.2g km; the velocity x %.2f fits it best"
            % (
                "%s the array at %.5f %.5f, %.3g km from its middle towards %.0f degrees" % (place, lon, lat, where[3], azimuth)
                if resolved
                else "towards %.0f degrees, its distance not resolved" % azimuth,
                r, m[q], long, short, factor,
            )
        )  # fmt: skip
        if not inside:
            step.say("    less certain than one inside: a sharp velocity contrast outside the array can look the same")
        if used.any():
            step.say("    it disturbs %d of the %d paths longer than two wavelengths; by azimuth (0-180): %s"
                     % (len(hit), used.sum(), by_azimuth(phi[used], np.isin(np.flatnonzero(used), hit))))  # fmt: skip
    return row, sources, disturbed


def by_azimuth(phi, hit):
    """Share of the paths hit in sectors of 30 degrees, as text."""
    out = []
    for a in range(0, 180, 30):
        q = (phi >= a) & (phi < a + 30)
        if q.any():
            out.append("%d-%d: %.0f %%" % (a, a + 30, 100 * hit[q].mean()))
    return ", ".join(out)
