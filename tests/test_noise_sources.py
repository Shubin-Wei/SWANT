"""swant.noise_sources (swant sources) on correlations of known sources."""

import csv

import h5py
import numpy as np
import pytest
from scipy.special import j0

from swant import api, geo, noise_sources
from swant import noise_sources as N
from swant.config import ConfigError
from swant.step import Step
from tests import figure_made
from tests.test_pipeline import _config

RNG = np.random.default_rng(4)
XY = RNG.uniform(-5, 5, (25, 2))
I, J = np.triu_indices(25, 1)
DIST = np.hypot(*(XY[I] - XY[J]).T)
BAND = N.Band(np.linspace(1.0, 2.0, 12), 2 * np.pi * np.linspace(1.0, 2.0, 12) / 2.0)


def even(search):
    return np.ones(len(search.azimuth))


@pytest.fixture(scope="module")
def search():
    return N.Search(XY, BAND, DIST.max(), 2)


def source(point, share):
    d = np.hypot(*(XY - point).T)
    return share * np.exp(-1j * np.outer(d[J] - d[I], BAND.k))


def matrix(S):
    return N.as_matrix(S, I, J, len(XY))


def test_bands_lie_between_the_spacing_and_the_narrowest_width():
    f = np.linspace(0.1, 10, 400)
    bands = N.split_bands(f, np.full(400, 2.0), 0.25, 4.0, 10.0)
    assert bands[0].freqs[0] == pytest.approx(0.5, abs=0.03) and bands[-1].freqs[-1] == pytest.approx(4.0, abs=0.03)
    assert len(bands) == 3 and np.diff(bands[0].freqs).max() <= 2.0 / (2 * 10.0) + 1e-9
    assert N.split_bands(f, np.full(400, 2.0), 0.25, 0.4, 10.0) == []
    line = np.c_[np.arange(10.0), 0.5 * np.arange(10.0)]
    assert N.extent(line) == pytest.approx((0, np.hypot(9, 4.5)), abs=0.1)


def test_fit_is_one_at_a_single_source_and_for_its_plane_wave(search):
    q = len(search.points) // 2 + 7
    m, p = search.fit(matrix(source(search.points[q], 0.3))[None])
    assert m[0].argmax() == q and m[0, q] == pytest.approx(1, abs=1e-5)
    np.testing.assert_allclose(search.spots(np.array([q]))[0], m[0], atol=1e-4)
    wave = np.exp(-1j * np.outer(N.plane_paths(XY, search.azimuth[[30]])[0], BAND.k))
    m, p = search.fit(matrix(wave[I].conj() * wave[J])[None])
    assert p[0].argmax() == 30 and p[0, 30] == pytest.approx(1, abs=1e-5)


def test_synthetic_noise_without_a_source_is_that_of_even_noise(search):
    S = N.without_source(search, I, J, even(search), 0.0, 2.0, 0.0, DIST.max(), np.random.default_rng(0))
    np.testing.assert_allclose(S, 2 * j0(BAND.k * DIST[:, None]), atol=1e-3)
    S = N.without_source(search, I, J, even(search), 0.0, 1.0, 0.5, DIST.max(), np.random.default_rng(0))
    assert np.std(S - j0(BAND.k * DIST[:, None])) == pytest.approx(0.5, rel=0.1)
    signal, noise = N.signal_and_noise(3 * S, 1.5 * np.ones((5, 5)), BAND.k, DIST)
    assert noise == 1.5 and signal == pytest.approx(3, rel=0.1)


def test_two_sources_are_found_and_no_third(search):
    ratios, fits = N.trials(search, I, J, even(search), 0.01, 1.0, 0.1, DIST.max())
    limits, floors = np.maximum(1, ratios.max(axis=0)), fits.max(axis=0)
    noise = 0.1 * (RNG.standard_normal((len(I), 12)) + 1j * RNG.standard_normal((len(I), 12)))
    S = j0(BAND.k * DIST[:, None]) + noise
    m, _, (_, _, ratio), found = N.find(search, matrix(S), limits, floors)
    assert not found and m.shape == (len(search.points),) and (ratio <= limits).all()
    a, b = np.array([1.5, 1.0]), np.array([-2.0, -1.0])
    *_, found = N.find(search, matrix(S + source(a, 0.5) + source(b, 0.4)), limits, floors)
    assert len(found) == 2
    for (q, ratio, _), point in zip(found, (a, b)):
        assert np.hypot(*(search.points[q] - point)) < 0.25 * BAND.wavelength and ratio > limits[0]


def test_removing_a_source_leaves_the_rest(search):
    point = np.array([1.5, 1.0])
    M = matrix(source(point, 0.5))
    d = np.hypot(*(XY - point).T)
    wave = np.exp(-1j * np.outer(BAND.k, d))
    bent = np.exp(0.4j * RNG.standard_normal(25)) * RNG.uniform(0.7, 1.3, 25)  # as a medium changes it
    M *= bent.conj()[:, None] * bent
    N.remove(M, wave)
    assert np.abs(M).max() < 0.05


def test_the_wave_of_a_source_beside_the_path_comes_early():
    xy = np.array([[-1.0, 0.0], [1.0, 0.0]])
    path = N.point_paths(xy, np.array([[0.0, 1.0], [3.0, 0.0], [0.5, 0.0]]))
    np.testing.assert_allclose([N.lead(p, np.array([2.0]), [0], [1])[0] for p in path], [2, 0, 1])


@pytest.mark.parametrize("one_sided", (False, True))
def test_the_command_finds_the_source_and_refuses_love_waves(tmp_path, monkeypatch, one_sided):
    """One-sided correlations, the average of both sides, still show the place, but not where distant noise is from."""
    fs, half, c = 20.0, 400, 2.0
    lon, lat = 100 + XY[:, 0] / 85, 40 + XY[:, 1] / 111
    middle = 0.5 * (lon.min() + lon.max()), 0.5 * (lat.min() + lat.max())
    km = geo.km_per_degree(middle[1])
    xy = np.c_[(lon - middle[0]) * km[0], (lat - middle[1]) * km[1]]
    point = np.array([1.5, 1.0])
    dist, d = np.hypot(*(xy[I] - xy[J]).T), np.hypot(*(xy - point).T)
    f = np.fft.rfftfreq(2 * half, 1 / fs)
    S = j0(2 * np.pi * f / c * dist[:, None]) + 0.4 * np.exp(-2j * np.pi * np.outer(d[J] - d[I], f / c))
    x = np.fft.irfft(S * ((f > 0.3) & (f < 5)), 2 * half)  # positive lags: from station 1 to station 2
    cfg = _config(tmp_path, data=dict(velocity_range_kms=[1.0, 3.0]))
    names = np.array(["S%02d" % k for k in range(25)], "S")
    with Step(cfg, "1_clean", ["data", "clean"]):
        pass
    with Step(cfg, "2_cc", ["data", "cc"]) as step, h5py.File(step.path("stack.h5"), "w") as h:
        ccf = np.c_[x[:, -half:], x[:, : half + 1]]
        h["ccf"], h["count"] = 0.5 * (ccf + ccf[:, ::-1]) if one_sided else ccf, np.ones(len(I))
        h.attrs["one_sided"] = one_sided
        for e, q in (("1", I), ("2", J)):
            h["sta" + e], h["lon" + e], h["lat" + e] = names[q], lon[q], lat[q]
        h.attrs["fs"] = fs
    freqs = np.linspace(0.8, 2.5, 18)
    with Step(cfg, "3_disp", ["data", "disp"]) as step:
        np.savetxt(step.path("median_vs_reference.csv"), np.c_[freqs, 0 * freqs, 0 * freqs, 0 * freqs + c],
                   delimiter=",", header="frequency_hz,pairs_c,median_c_kms,c_ref_kms", comments="")  # fmt: skip
        with h5py.File(step.path("measurements.h5"), "w") as h:
            h["freqs"], h["reason"] = freqs, np.zeros((50, 18), int)
            h["c"] = c * (1 + 0.01 * RNG.standard_normal((50, 18)))
    monkeypatch.setattr(noise_sources, "TRIALS", 19)
    api.run("sources", cfg)
    out = tmp_path / "out" / "5_sources"
    sources, bands, paths = (
        np.genfromtxt(out / "data" / name, delimiter=",", names=True, dtype=None, encoding=None, ndmin=1)
        for name in ("sources.csv", "bands.csv", "affected_paths.csv")
    )
    assert bands["path_scatter"] == pytest.approx(0.01, rel=0.2) and bands["sources"].tolist() == [1]
    with open(out / "data" / "bands.csv") as fh:
        assert [row["plane_azimuth_deg"] == "" for row in csv.DictReader(fh)] == [one_sided]
    assert ("(one-sided correlations)" in (out / "log.txt").read_text()) == one_sided
    assert sources["place"].tolist() == ["inside"] and sources["velocity_factor"][0] == pytest.approx(1, abs=0.02)
    off = (sources["lon"][0] - middle[0]) * km[0] - point[0], (sources["lat"][0] - middle[1]) * km[1] - point[1]
    assert np.hypot(*off) < 0.15 * bands["wavelength_km"][0]
    assert paths.size == sources["paths_affected"][0] and (paths["lead_periods"] > 0.25).all()
    assert figure_made(out / "figures" / "sources.png") and "WARNING: local sources" in (out / "log.txt").read_text()
    with pytest.raises(ConfigError, match="Rayleigh waves only"):
        api.run("sources", {**cfg, "data": {**cfg["data"], "wave": "love"}})
    with pytest.raises(ConfigError, match="needs an areal array"):
        api.run("sources", {**cfg, "data": {**cfg["data"], "array": "line"}})


def test_stations_along_a_line_have_no_band():
    data = N.Data(None, None, np.array([0, 0, 1]), np.array([1, 2, 2]), None, np.array([10.0, 10.1, 10.2]),
                  np.zeros(3), np.array([[-11.0, 0], [0, 0.01], [11.0, 0]]), (10.1, 0.0))  # fmt: skip
    with pytest.raises(ConfigError, match="nearly straight line cannot"):
        N.array_bands(data, np.array([0.2, 1.0]), np.array([3.0, 2.0]))


def test_progress_during_a_band(monkeypatch):
    from threading import Event

    seen = Event()
    messages = []

    def say(text):
        messages.append(text)
        if "Monte Carlo trials: 10 / 99" in text:
            seen.set()

    monkeypatch.setattr(N, "PROGRESS_S", 0.01)
    with N.band_progress(say) as progress:
        progress("Monte Carlo trials: 10 / 99")
        assert seen.wait(2)
    assert any("elapsed" in line for line in messages)


def test_completed_bands_are_written_before_the_next_band(tmp_path, monkeypatch):
    cfg = _config(tmp_path, data=dict(velocity_range_kms=[1.0, 3.0]))
    data = N.Data(
        np.array([-1.0, 0.0, 1.0]),
        np.zeros((len(I), 3)),
        I,
        J,
        np.array([str(k) for k in range(len(XY))]),
        XY[:, 0],
        XY[:, 1],
        XY,
        (0.0, 0.0),
    )
    monkeypatch.setattr(N, "need", lambda *args: None)
    monkeypatch.setattr(N, "read_stack", lambda path: data)
    monkeypatch.setattr(N, "mean_velocity", lambda path: (BAND.freqs, 2 * np.pi * BAND.freqs / BAND.k))
    monkeypatch.setattr(N, "path_scatter", lambda path: (BAND.freqs, np.zeros(len(BAND.freqs))))
    monkeypatch.setattr(N, "array_bands", lambda *args: [BAND, BAND])
    out = tmp_path / "out" / N.FOLDER / "data"
    calls = []

    def one_band(*args):
        calls.append(1)
        if len(calls) == 2:
            for name in ("bands.csv", "sources.csv", "affected_paths.csv"):
                with (out / name).open() as fh:
                    assert len(list(csv.reader(fh))) == 2
            raise RuntimeError("stopped")
        return (tuple(range(14)), [tuple(range(17))], [[tuple(range(6))]])

    monkeypatch.setattr(N, "one_band", one_band)
    with pytest.raises(RuntimeError, match="stopped"):
        N.run(cfg)
    assert (out / "bands.csv").read_text().splitlines()[1].startswith("1,")
    assert (out / "sources.csv").read_text().splitlines()[1].startswith("1,1,")
    assert (out / "affected_paths.csv").read_text().splitlines()[1].startswith("1,")
    assert "band 2/2: 1-2 Hz, wavelength 1.33 km" in (out.parent / "log.txt").read_text()
