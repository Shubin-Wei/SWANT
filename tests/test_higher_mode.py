"""swant.higher_mode: the first higher mode against CPS, the levels, and the bias it takes off, against known answers."""

import os

import h5py
import numpy as np
import pytest
from scipy.special import j0

from swant import higher_mode as H
from swant.dispersion import empty_result
from swant.inversion.dsurf_overtone import overtone
from swant.signal import grid_freqs

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "examples", "scripts")


def test_overtone_of_a_layered_model_is_that_of_cps():
    """examples/scripts/modes_layered.csv: the modes of models.txt from Computer Programs in Seismology."""
    rows = [s.split("#")[0].split() for s in open(os.path.join(SCRIPTS, "models.txt"))]
    h, a, b, r = np.array([v for v in rows if len(v) == 4], np.float32).T
    mode, f, c = np.loadtxt(os.path.join(SCRIPTS, "modes_layered.csv"), delimiter=",", skiprows=1, usecols=(0, 1, 2)).T
    f1, c1 = f[mode == 1], c[mode == 1]
    above = lambda x: 1.002 * np.interp(x, f[mode == 0], c[mode == 0])  # noqa: E731  (the table is rounded to 1 m/s)
    got = overtone(len(h), h, a, b, r, 1 / f1, above(f1))
    assert np.isfinite(got[1:]).all()
    np.testing.assert_allclose(got[1:], c1[1:], rtol=2e-3)
    below = f[(mode == 0) & (f < 0.95 * f1[0])]
    assert np.isnan(overtone(len(h), h, a, b, r, 1 / below, above(below))).all()


FS, HALF, BAND = 20.0, 700, (0.3, 6.0)
FREQS = grid_freqs(0.5, 4.0)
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


TABLE = np.loadtxt(os.path.join(SCRIPTS, "modes_layered.csv"), delimiter=",", skiprows=1, usecols=(0, 1, 2)).T


def mode(m, f):
    """Phase velocity of a mode of the layered model at f; beyond the table that of its end."""
    k = TABLE[0] == m
    return np.interp(f, TABLE[1][k], TABLE[2][k])


def c0_of(f):
    return mode(0, f)


def c1_of(f):
    return mode(1, f)


def q_of(f):
    return np.where(np.asarray(f) >= 0.7, 1.0, 0.0)


def spectrum(f, r):
    knots = grid_freqs(0.2, 8.0)
    k0, k1 = (H.wavenumber(knots, c(knots))(2 * np.pi * f) for c in (c0_of, c1_of))
    return (j0(k0 * r) + q_of(f) * j0(k1 * r)) / (1 + q_of(f))


@pytest.mark.parametrize("late", [1.0, 1.2])
def test_levels_and_strength_of_two_modes_are_recovered(late):
    """late: the higher mode of the model starts at late x the frequency where that of the table does."""
    dist = np.random.default_rng(1).uniform(2, 12, 400)
    X = np.array([spectrum(FREQS, r) for r in dist]) + 0.01 * np.random.default_rng(2).standard_normal(
        (400, len(FREQS))
    )
    c0, c1 = (np.tile(v, (400, 1)) for v in (c0_of(FREQS) / 1.05, c1_of(FREQS / late) / 0.97))
    has = np.tile(q_of(FREQS / late) > 0, (400, 1))
    s0, s1, q = H.levels(
        0.4 * X, c0, c1, has, dist, FREQS, np.full(len(FREQS), 1.05)
    )  # whatever the scale of the spectra
    np.testing.assert_allclose(s0, 1.05, atol=3e-3)
    np.testing.assert_allclose((s1 * c1[0] / c1_of(FREQS))[q_of(FREQS) > 0], 1, atol=6e-3 if late == 1 else 0.02)
    np.testing.assert_allclose(q, q_of(FREQS), atol=0.06)


def test_the_higher_mode_is_continued_below_the_cutoff_of_the_model_with_its_slope():
    c1, k, n = np.outer(np.linspace(2, 3, 12), FREQS**-0.5), 5, len(FREQS)
    given = np.minimum(c1, 1.02 * c1[:, [k]])  # the half-space: 2 % above c1 at the cutoff
    np.testing.assert_allclose(H.continued(given, np.tile(np.arange(n) >= k, (12, 1)), FREQS), c1)
    for has in (np.zeros(n, bool), np.ones(n, bool), np.arange(n) == n - 1):  # no slope there, or nothing to continue
        np.testing.assert_array_equal(H.continued(given, np.tile(has, (12, 1)), FREQS), given)


def test_no_higher_mode_is_found_where_there_is_none():
    dist = np.random.default_rng(1).uniform(2, 12, 400)
    X = np.array([j0(H.wavenumber(FREQS, c0_of(FREQS))(2 * np.pi * FREQS) * r) for r in dist])
    X += 0.05 * np.random.default_rng(2).standard_normal(X.shape)
    c0, c1 = (np.tile(v, (400, 1)) for v in (c0_of(FREQS) / 1.05, c1_of(FREQS)))
    q = H.levels(X, c0, c1, np.tile(FREQS >= 0.85, (400, 1)), dist, FREQS, np.full(len(FREQS), 1.05))[2]
    np.testing.assert_array_equal(q, 0)


def _stack(path, dist):
    f = np.fft.rfftfreq(2 * HALF, 1 / FS)
    b0, b1 = np.searchsorted(f, BAND)
    S = np.zeros((len(dist), HALF + 1), complex)
    for q, r in enumerate(dist):
        S[q, b0:b1] = spectrum(f[b0:b1], r) * H.band_taper(f, b0, b1)
    x = np.fft.irfft(S, 2 * HALF)
    with h5py.File(path, "w") as h:
        h["ccf"] = np.c_[x[:, -HALF:], x[:, : HALF + 1]].astype(np.float32)
        h.attrs.update(fs=FS, maxlag=HALF / FS, fmin=BAND[0], fmax=BAND[1])
    return x[:, : HALF + 1]


def _corrected(tmp_path, monkeypatch, factor):
    """Measurements of two-mode correlations corrected with a model that is factor [pair] times the true velocities
    -> (accepted, c before, c after, log)."""
    dist = np.linspace(4, 10, 40)
    sym = _stack(tmp_path / "stack.h5", dist)
    n, nf = len(dist), len(FREQS)
    u = 1 / H.wavenumber(FREQS, c0_of(FREQS))(2 * np.pi * FREQS, 1)
    m = {k: np.tile(v, (n, 1)) for k, v in empty_result(nf).items() if k != "side"} | {"side": np.zeros(n, np.int8)}
    free = {**P, "snr_min": 0.0, "max_jackknife_rel": None}
    with np.errstate(all="ignore"):
        for q in range(n):
            one = H.measure_pair(sym[q], np.empty((0, HALF + 1)), dist[q], FS, FREQS, c0_of(FREQS), u, free)
            for k in ("c", "u", "reason", "reason_u", "snr"):
                m[k][q] = one[k]
    ok, before, said = (m["reason"] == 0) & np.isfinite(m["c"]), m["c"].copy(), []

    def model(path, coords, f, *_):
        return *(np.outer(factor * np.ones(n), c(f)) for c in (c0_of, c1_of)), np.tile(q_of(f) > 0, (n, 1))

    monkeypatch.setattr(H, "model_velocities", model)
    coords = {k: np.zeros(n) for k in ("lon1", "lat1", "lon2", "lat2")}
    m["sigma"] = 0.01 * before
    H.correct(m, tmp_path / "stack.h5", "model", coords, dist, FREQS, c0_of(FREQS), u, P, 1, log=said.append)
    np.testing.assert_allclose(m["sigma"], 0.01 * m["c"] ** 2 / before)  # d(1 / c) stays: sigma goes with c^2
    return ok, before, m["c"], " ".join(said)


def test_bias_of_the_higher_mode_is_taken_off_with_a_model_that_is_5_percent_slow(tmp_path, monkeypatch):
    ok, before, after, said = _corrected(tmp_path, monkeypatch, 0.95)
    band = (FREQS > 0.75) & (FREQS < 1.4)
    error = lambda c: np.percentile(np.abs(c / c0_of(FREQS) - 1)[ok & band], 68)  # noqa: E731
    assert error(before) > 0.01
    assert error(after) < 0.3 * error(before)
    assert "WARNING" not in said


def test_nothing_is_corrected_with_a_model_that_misses_the_paths(tmp_path, monkeypatch):
    ok, before, after, said = _corrected(tmp_path, monkeypatch, np.where(np.arange(40) % 2, 0.88, 1.12))
    high = FREQS > 1.4  # 12 % is more than a quarter of a cycle on every path
    np.testing.assert_array_equal(after[:, high][ok[:, high]], before[:, high][ok[:, high]])


def test_own_curves_continue_the_values_of_a_pair_with_the_shape_of_the_model():
    c0, c, ok = np.array([[1.0, 2.0, 3.0, 4.0]] * 2), np.array([[2.2, 9.9]] * 2), np.array([[True, False], [False] * 2])
    np.testing.assert_allclose(H.own_curves(c, ok, c0, np.array([1, 2])), [1.1 * c0[0], c0[0]])


@pytest.mark.parametrize("change, said", [
    ({"disp": {"direction_correction": True}}, "even noise"), ({"data": {"topography": "h.nc"}}, "level ground"), ({}, "3-D model"),
])  # fmt: skip
def test_config_refuses_what_the_correction_cannot_use(tmp_path, change, said):
    from swant import config

    model = tmp_path / "model.txt"
    model.write_text("0 1.0\n1 2.0\n")
    cfg = config.load(os.path.join(SCRIPTS, "..", "example.yaml"))
    cfg["output_dir"] = str(tmp_path / "out")
    cfg["disp"]["higher_mode_model"] = str(model)
    for section, values in change.items():
        cfg[section].update(values)
    with pytest.raises(config.ConfigError, match=said):
        config.check_disp(cfg)
