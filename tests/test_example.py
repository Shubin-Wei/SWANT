"""swant example: the travel times and records of the invented arrays."""

import numpy as np
import pytest
from scipy.optimize import brentq
from scipy.special import hankel2

from swant import cli, example
from swant import example_model as M
from swant.inversion.dsurf_disp96 import brocher


def test_travel_times_where_the_velocity_grows_evenly():
    """Exact times in v = 1.5 + 0.03 (x + 15): Slotnick (1959), circular rays."""
    x = np.arange(-15, 15.01, 0.2)
    c = np.broadcast_to((1.5 + 0.03 * (x + 15))[:, None], (len(x), len(x)))[None]
    station, points = np.array([[1.13, -2.37]]), np.random.default_rng(0).uniform(-14, 14, (500, 2))
    a, b = 1.5 + 0.03 * (station[0, 0] + 15), 1.5 + 0.03 * (points[:, 0] + 15)
    r2 = ((points - station) ** 2).sum(axis=1)
    exact = np.arccosh(1 + 0.03**2 * r2 / (2 * a * b)) / 0.03
    time = M.travel_times(station, points, x, np.ascontiguousarray(c))[:, 0, 0]
    np.testing.assert_allclose(time[r2 > 1], exact[r2 > 1], rtol=0.0025)


def test_the_fastest_path_goes_around_slow_ground():
    x = np.arange(-5, 5.01, 0.1)
    c = np.full((1, len(x), len(x)), 2.0)
    c[0, 40:61, 40:61] = 0.5  # 2 km wide, between the two points
    time = M.travel_times(np.array([[-3.0, 0.0]]), np.array([[3.0, 0.0]]), x, c)[0, 0, 0]
    around = (2 * np.hypot(2, 1) + 2) / 2.0
    assert time == pytest.approx(around, rel=0.03)


def test_the_model_has_the_measured_velocities():
    p, q = M.GRANITE_CENTRE
    x, y = M.TRACE + p * np.cos(M.STRIKE) + q * np.sin(M.STRIKE), -p * np.sin(M.STRIKE) + q * np.cos(M.STRIKE)
    np.testing.assert_allclose(M.structures(x, y, np.array([0.775, 2.15])), [2.80, 3.25], atol=0.01)  # granite
    np.testing.assert_allclose(M.structures(2.0, 0.0, np.array([0.0, 0.2])), [0.5, 0.7], atol=0.01)  # basin
    np.testing.assert_allclose(
        M.structures(13.0, 0.0, np.array([0.19, 1.0, 4.0])), [1.80, 2.505, 3.30], atol=0.01
    )  # rock


def test_the_small_scales_have_the_spectrum_of_borehole_logs():
    """The correlation at r correlation lengths is the integral of k^2 S(k) sin(k r) / (k r), S the spectrum."""
    k = np.linspace(1e-3, M.LARGEST_K, 4000)
    spectrum = k**2 * (1 + k**2) ** -1.55
    waves = M._waves(40000)[0]
    for r in (0.25, 0.5, 1.0, 2.0):
        expected = (spectrum * np.sinc(k * r / np.pi)).sum() / spectrum.sum()
        for shift in np.diag([0.75, 0.75, 0.15]) * r:  # km
            assert np.cos(waves @ shift).mean() == pytest.approx(expected, abs=0.015)
    rng = np.random.default_rng(0)
    x, y, z = rng.uniform(-15, 15, 40000), rng.uniform(-15, 15, 40000), rng.uniform(0, 8, 40000)
    small = M.small_scales(x, y, z)
    assert small.std() == pytest.approx(0.05, rel=0.05) and abs(small.mean()) < 0.002
    np.testing.assert_allclose(M.vs(x, y, z), M.structures(x, y, z) * (1 + small))


def test_the_velocity_of_a_column_of_one_rock():
    """The root of Rayleigh's equation (Aki and Richards 2002, eq. 5.56) in a half-space."""
    vs = np.full(len(M.TOPS), 2.0)
    vp = float(brocher(vs)[0][0])
    equation = lambda c: (2 - c**2 / 4) ** 2 - 4 * np.sqrt((1 - c**2 / vp**2) * (1 - c**2 / 4))  # noqa: E731
    np.testing.assert_allclose(M.column_velocity(vs, np.array([1.0, 3.0])), brentq(equation, 1.5, 1.99), rtol=5e-4)


def test_the_waves_of_a_source():
    x = np.linspace(0.01, 200, 4000)
    np.testing.assert_allclose(example.hankel(x, np.ones_like(x)), hankel2(0, x), rtol=1e-4)
    f, c, r = np.array([0.5, 1.3]), 2.0, 7.0  # one velocity at all frequencies
    times = np.full((1, 1, len(example.FREQS)), r / c)
    expected = hankel2(0, 2 * np.pi * f * r / c) * np.exp(-np.pi * f * r / (c * example.Q))
    np.testing.assert_allclose(example.waves(f)(times)[0, 0], expected, rtol=2e-4)


def test_the_arrays():
    sizes = {kind: example.stations(kind) for kind in example.DAYS}
    assert {kind: len(names) for kind, (_, names) in sizes.items()} == dict(quick=36, dense=100, line=81)
    for xy, names in sizes.values():
        assert len(set(names)) == len(xy) and np.abs(xy).max() < example.REACH
    xy = sizes["line"][0]
    assert M.across_along(*xy.T)[1].std() < 0.02  # straight across the fault
    np.testing.assert_allclose(np.c_[example.km(*example.lonlat(*xy.T))], xy, atol=1e-9)


def test_records_of_a_few_stations(tmp_path, monkeypatch, capsys):
    """Four minutes of noise over even ground."""
    monkeypatch.setitem(example.DAYS, "quick", 240 / 86400)
    monkeypatch.setattr(example, "maps", lambda cores: np.full((len(example.FREQS), *example.GRID.shape * 2), 2.0))
    places = example.stations("quick")
    monkeypatch.setattr(example, "stations", lambda kind: (places[0][:3], places[1][:3]))
    out = tmp_path / "data"
    assert cli.main(["example", "quick", "-o", str(out), "--cores", "1"]) == 0
    assert sorted(p.name for p in (out / "raw").iterdir()) == ["Q001.mseed", "Q002.mseed", "Q003.mseed"]
    assert len((out / "stations.txt").read_text().splitlines()) == 4
    import obspy

    record = obspy.read(out / "raw" / "Q001.mseed")[0]
    assert record.stats.npts == 2400 and record.stats.sampling_rate == 10 and record.data.std() > 0
    assert cli.main(["example", "quick", "-o", str(out)]) == 1 and "give a new folder" in capsys.readouterr().err
