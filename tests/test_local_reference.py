"""The per-pair reference of a line against known local curves: exact correlations of a line whose velocity changes
along it (path-average phase slowness, Woodhouse & Dziewonski 1984), at several positions of the slow part."""

import numpy as np
import pytest
from scipy.special import j0

from swant import fj, local_reference, reference
from swant.config import ConfigError, check_disp, defaults
from swant.geo import km_per_degree
from swant.signal import grid_freqs

FS, MAXLAG, SPACING, N = 20.0, 30.0, 0.2, 41


def fast(f):
    return 1.0 + 1.6 / (1 + (f / 0.9) ** 1.6)


def slowness(x, f, slow_part):
    """Local phase slowness: 35 % slower inside slow_part, more so at high frequency."""
    inside = (x >= slow_part[0]) & (x <= slow_part[1])
    return (1 + 0.54 * inside * f**2 / (f**2 + 0.8**2)) / fast(f)


def line(slow_part, azimuth=0.0):
    s = (np.arange(N) - N // 2) * SPACING
    i, j = np.triu_indices(N, 1)
    freqs = grid_freqs(0.4, 5.0)
    grid = np.linspace(s[0], s[-1], 1601)

    def path_c(f):
        integral = np.r_[0, np.cumsum(slowness(0.5 * (grid[1:] + grid[:-1]), f, slow_part) * np.diff(grid))]
        return (s[j] - s[i]) / (np.interp(s[j], grid, integral) - np.interp(s[i], grid, integral))

    half = int(MAXLAG * FS)
    f_fft = np.fft.rfftfreq(2 * half, 1 / FS)
    band = (f_fft >= 0.2) & (f_fft <= 8.0)
    spectrum = np.zeros((len(i), f_fft.size))
    for k in np.flatnonzero(band):
        spectrum[:, k] = j0(2 * np.pi * f_fft[k] * (s[j] - s[i]) / path_c(f_fft[k]))
    g = np.fft.irfft(spectrum, 2 * half, axis=1)
    ccf = np.c_[g[:, -half:], g[:, : half + 1]]
    kx, ky = km_per_degree(35.0)
    a = np.radians(azimuth)
    lon, lat = 105 + s * np.cos(a) / kx, 35 + s * np.sin(a) / ky
    coords = dict(lon1=lon[i], lat1=lat[i], lon2=lon[j], lat2=lat[j])
    return freqs, s[j] - s[i], ccf, coords, np.array([path_c(f) for f in freqs]).T


def wrong_starts(c, c_true, freqs, dist):
    """Fraction of the pairs whose cycle count at their first frequency (2 wavelengths) would be wrong."""
    k = np.argmax(dist[:, None] * freqs / c_true >= 2, axis=1)
    q = np.flatnonzero(dist[:, None][:, 0] * freqs[k] / c_true[np.arange(len(k)), k] >= 2)
    return np.mean(np.abs(dist[q] * freqs[k[q]] * (1 / c[q, k[q]] - 1 / c_true[q, k[q]])) >= 0.5)


@pytest.mark.parametrize("slow_part, azimuth", [((-1.5, 1.5), 0), ((-4.0, -1.0), 40), ((0.5, 4.0), 115)])
def test_pair_references_follow_a_slow_part_anywhere_on_the_line(slow_part, azimuth):
    freqs, dist, ccf, coords, c_true = line(slow_part, azimuth)
    X = fj.causal_spectra_at(ccf, FS, MAXLAG, freqs)
    c_scan = reference.scan_velocities([0.8, 3.0])
    picks = fj.ridge(fj.image(X, dist, freqs, c_scan), c_scan, freqs, None, 10.0)
    c_one = fj.smooth_curve(freqs, picks)
    u_one = reference.group_velocity(freqs, c_one)
    c = local_reference.pair_curves(
        X, dist, coords, np.arange(len(dist)), freqs, c_one, u_one, c_scan, 4.0, lambda *a: None
    )
    used = dist[:, None] * freqs / c_true >= 2
    assert np.median(np.abs(c / c_true - 1)[used]) < 0.03
    assert wrong_starts(c, c_true, freqs, dist) <= 0.01
    assert np.median(np.abs(c / c_true - 1)[used]) < 0.5 * np.median(np.abs(c_one / c_true - 1)[used])


def test_path_average_of_two_halves():
    nodes = np.linspace(-2, 2, 9)
    curves = np.where(nodes < 0, 1.0, 2.0)[:, None]
    c = local_reference.path_average(np.array([-2.0, 0.5, 1.5]), np.array([-1.0, 1.5, 0.5]), nodes, curves)
    assert np.allclose(c[:, 0], [1.0, 2.0, 2.0])


def test_curve_is_continued_with_its_group_velocity_where_it_rises():
    f = np.array([1.0, 1.5, 2.0, 3.0, 4.0])
    c = np.array([2.0, 1.7, 1.5, 1.6, 1.8])
    out = local_reference.hold_group_velocity(f, c, reference.group_velocity(f, c))
    assert np.allclose(out[:2], c[:2]) and np.all(np.diff(out) < 0)


def test_local_windows_only_for_the_fj_reference_of_a_line():
    cfg = defaults()
    cfg["data"]["array"] = "line"
    assert reference.local_windows(cfg)
    cfg["disp"]["fj_window_wavelengths"] = None
    assert not reference.local_windows(cfg)
    cfg["disp"]["fj_window_wavelengths"] = 4.0
    cfg["data"]["array"] = "areal"
    assert not reference.local_windows(cfg)


def test_window_shorter_than_a_wavelength_is_refused(tmp_path):
    cfg = defaults()
    cfg["output_dir"] = str(tmp_path)
    cfg["data"]["velocity_range_kms"] = [0.8, 3.0]
    cfg["disp"]["fj_window_wavelengths"] = 0.5
    with pytest.raises(ConfigError, match="fj_window_wavelengths"):
        check_disp(cfg)
