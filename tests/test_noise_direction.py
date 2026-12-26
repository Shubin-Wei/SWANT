"""swant.noise_direction: plane-wave correlations, noise energy, bias and correction, against closed forms."""

import h5py
import numpy as np
import pytest
from scipy.special import j0, j1

from swant import noise_direction as N
from swant.dispersion import REASONS, empty_result
from swant.geo import geodesic_km
from swant.signal import grid_freqs

FS, NLAG, BAND = 20.0, 401, (0.4, 8.0)
FREQS = grid_freqs(1.5, 5.0)
P = dict(
    group_window=0.3,
    snr_min=10.0,
    min_wavelengths=2.0,
    group_min_wavelengths=3.0,
    reference_error=0.1,
    max_jackknife_rel=0.02,
    slip_cycles=0.3,
    min_points=6,
    alpha_mode="wavelength",
    phase_match_isolate=True,
)
NOISE_FREE = {**P, "snr_min": 0.0, "min_wavelengths": 1.0, "max_jackknife_rel": None}


def c_of(f):
    return 1.0 + 0.8 / (1.0 + np.asarray(f, float))


def u_of(f):
    f = np.asarray(f, float)
    return c_of(f) / (1 - np.gradient(np.log(c_of(f)), np.log(f)))


def smooth(az):
    return 1 + 0.5 * np.cos(np.radians(az - 50)) + 0.3 * np.cos(np.radians(2 * (az - 20)))


def second(az):
    return -0.5 * np.cos(np.radians(az - 50)) - 1.2 * np.cos(np.radians(2 * (az - 20)))


def test_plane_waves_have_the_closed_form_of_even_and_cosine_energy():
    kr, phi = np.array([0.5, 12.0, 80.0]), np.array([10.0, 130.0, 300.0])
    wave = N.plane_waves(kr, phi)
    np.testing.assert_allclose(wave.sum(axis=1), j0(kr), atol=1e-12)
    cosine = wave @ np.cos(np.radians(N.AZIMUTHS - 40))  # E is linear between the azimuths: within 1e-3
    np.testing.assert_allclose(cosine, 1j * j1(kr) * np.cos(np.radians(phi - 40)), atol=1e-3)


def test_energy_is_recovered_from_the_spectra_of_the_pairs():
    rng = np.random.default_rng(0)
    kr, phi = rng.uniform(12, 80, 400), rng.uniform(0, 360, 400)
    true = smooth(N.AZIMUTHS)
    C = N.plane_waves(kr, phi) @ true + 0.02 * (rng.standard_normal(400) + 1j * rng.standard_normal(400))
    np.testing.assert_allclose(N.energy(0.3 * C, kr, phi), true, atol=0.15)  # whatever the scale of C


def _bias(E, dist, phi, side=0, ratio=1.0):
    N._init(dict(E=np.tile(E, (len(FREQS), 1)), freqs=FREQS, fs=FS, nlag=NLAG, band=BAND, p=NOISE_FREE))
    return N.bias(dist, phi, side, ratio, c_of(FREQS), u_of(FREQS))


@pytest.mark.parametrize("phi", [15.0, 105.0])
def test_bias_of_slowly_varying_energy_is_that_of_the_stationary_phase(phi):
    dist = 3.0
    kr = 2 * np.pi * FREQS * dist / c_of(FREQS)
    far = kr > 2 * np.pi * 2
    b = _bias(smooth(N.AZIMUTHS), dist, phi)[far]
    expected = (second(phi) + second(phi + 180)) / (2 * (smooth(phi) + smooth(phi + 180)) * kr[far] ** 2)
    np.testing.assert_allclose(b, expected, atol=0.15 * np.abs(expected).max())
    assert np.abs(_bias(np.ones(len(N.AZIMUTHS)), dist, phi)[far]).max() < 1e-9


@pytest.mark.parametrize("ratio", [0.65, 1.35])
def test_a_path_much_slower_or_faster_than_the_reference_has_a_bias(ratio):
    """Its group velocity was left at that of the reference: the arrival fell out of the window it is looked for in."""
    b = _bias(smooth(N.AZIMUTHS), 3.0, 15.0, ratio=ratio)
    expected = ratio**2 * _bias(smooth(N.AZIMUTHS), 3.0, 15.0)  # goes with 1 / (kr)^2
    np.testing.assert_allclose(b, expected, atol=0.15 * np.abs(expected).max())


def test_positive_lags_see_the_energy_from_behind_station_1():
    """Positive lags travel from station 1 to station 2: a path to the north sees the energy from the south."""
    az = N.AZIMUTHS
    south = 1 + 0.9 * np.cos(np.radians(az - 180)) ** 9  # peaked in the south, a trough in the north
    b_pos, b_neg = (_bias(south, 3.0, 0.0, side)[10:] for side in (1, -1))
    assert (b_pos < 0).all() and (b_neg > 0).all()


def test_correct_takes_the_bias_off_and_rejects_what_it_cannot_tell(tmp_path):
    rng = np.random.default_rng(2)
    lon, lat = 105 + rng.uniform(0, 0.06, 16), 35 + rng.uniform(0, 0.05, 16)
    i, j = np.triu_indices(16, 1)
    coords = dict(lon1=lon[i], lat1=lat[i], lon2=lon[j], lat2=lat[j])
    dist, phi = geodesic_km(**coords)
    true = 1 + 8 * np.exp(-0.5 * (((N.AZIMUTHS - 60 + 180) % 360 - 180) / 25) ** 2)
    f = np.fft.rfftfreq(NLAG - 1, 1 / FS)[1:]
    S = np.zeros((len(dist), f.size + 1), complex)
    for k, fk in enumerate(f):
        S[:, k + 1] = N.plane_waves(2 * np.pi * fk * dist / c_of(fk), phi) @ true / true.mean()
    x = np.fft.irfft(S, NLAG - 1)
    with h5py.File(tmp_path / "stack.h5", "w") as h:
        h["ccf"], h["az_deg"] = np.c_[x[:, -(NLAG // 2) :], x[:, : NLAG // 2 + 1]], phi
        h.attrs.update(fs=FS, fmin=BAND[0], fmax=BAND[1])
    # the measured values: the truth with the bias of the true energy; short paths not accepted
    m = {k: np.array([v] * len(dist)) for k, v in empty_result(len(FREQS)).items()}
    bias = np.array([_bias(true, d, p) for d, p in zip(dist, phi)])
    m["c"], m["snr"] = c_of(FREQS) * (1 + np.where(np.isfinite(bias), bias, 0)), np.full(bias.shape, 50.0)
    m["reason"][dist[:, None] < 2 * c_of(FREQS) / FREQS] = REASONS["path_short"]
    before = m["c"].copy()
    m["sigma"] = 0.01 * before
    E = N.correct(m, tmp_path / "stack.h5", coords, dist, FREQS, c_of(FREQS), u_of(FREQS), P, 2, lambda *_: None)
    np.testing.assert_allclose(m["sigma"], 0.01 * m["c"])  # c / (1 + bias): the same factor
    known = (m["reason"] == 0) & np.isfinite(bias)
    assert known.sum() > 0.8 * (dist[:, None] >= 2 * c_of(FREQS) / FREQS).sum()
    e0, e1 = (np.abs(v / c_of(FREQS) - 1)[known] for v in (before, m["c"]))
    assert np.percentile(e1, 90) < 0.35 * np.percentile(e0, 90)
    assert np.corrcoef(E.mean(axis=0), true)[0, 1] > 0.97
    lost = (m["reason"] & REASONS["source_direction"]) > 0
    assert np.isnan(m["direction_bias"][lost]).all()
