"""swant.orientation (swant orient): instruments turned, exchanged and dead by a known amount in noise from all sides."""

import h5py
import numpy as np
import pytest

from swant import api, geo
from swant import orientation as O
from swant.clean import save_day
from swant.config import ConfigError
from swant.plotting import orientation_figure
from swant.step import Step
from tests import figure_made
from tests.test_pipeline import _config

M, FS, C = 25, 4.0, 2.0  # stations, Hz, km/s
TURNED, REVERSED, DEAD = {3: 40.0, 11: -120.0, 20: 175.0}, (5, 14), 8


@pytest.fixture(scope="module")
def noise():
    """(xy, records [station, 2, sample]): Rayleigh and Love waves from all sides."""
    rng = np.random.default_rng(3)
    a = (np.arange(5) - 2) * 1.5
    xy = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2) + rng.uniform(-0.3, 0.3, (M, 2))
    n = 40000
    f = np.fft.rfftfreq(n, 1 / FS)
    use = np.flatnonzero((f > 0.05) & (f < 0.8))
    spectra = np.zeros((M, 2, f.size), complex)
    for wave in range(80):
        azimuth = rng.uniform(0, 2 * np.pi)
        motion = azimuth + (np.pi / 2 if wave % 2 else 0)
        late = np.outer(xy @ [np.sin(azimuth), np.cos(azimuth)], 2 * np.pi * f[use] / C)
        s = np.exp(-1j * late) * (rng.standard_normal(use.size) + 1j * rng.standard_normal(use.size))
        spectra[:, 0, use] += np.cos(motion) * s
        spectra[:, 1, use] += np.sin(motion) * s
    x = np.fft.irfft(spectra, n, axis=2)
    x /= x.std()
    for k, turn in TURNED.items():
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        x[k] = [c * x[k, 0] + s * x[k, 1], c * x[k, 1] - s * x[k, 0]]
    x[REVERSED[0]] = x[REVERSED[0], ::-1].copy()
    x[REVERSED[1], 1] *= -1
    x[DEAD, 0] *= 1e-3
    return xy, (x + 0.1 * rng.standard_normal(x.shape) * x.std(axis=2, keepdims=True)).astype(np.float32)


def test_bands_reach_from_the_longest_pair_to_the_usual_neighbours():
    r = np.abs(np.arange(11.0)[:, None] - np.arange(11.0))
    bands = O.half_octaves(r, 3.0, (0.0, 10.0))
    lobe = 2.405 / (2 * np.pi)
    assert bands[0][0] == pytest.approx(lobe * 3.0 / 10) and lobe * 3.0 / 1.42 < bands[-1][1] <= lobe * 3.0
    assert O.half_octaves(r, 3.0, (0.2, 0.5))[0][0] == 0.2


def _cleaned(tmp_path, xy, x, prefilter_hz=()):
    """The configuration of a run whose swant clean gave the records x at the places xy (km)."""
    names = ["S%02d" % k for k in range(len(xy))]
    kx, ky = geo.km_per_degree(30.0)
    cfg = _config(tmp_path)
    cfg["data"].update(wave="love", velocity_range_kms=[1.0, 3.0])
    cfg["clean"]["fs_hz"] = FS
    with Step(cfg, "1_clean", ["data", "clean"]) as step:
        (tmp_path / "out" / "1_clean" / "data" / "days").mkdir()
        with open(step.path("stations_used.csv"), "w") as fh:
            fh.write("name,longitude,latitude,elevation\n")
            fh.writelines("%s,%.7f,%.7f,0\n" % (n, 100 + p[0] / kx, 30 + p[1] / ky) for n, p in zip(names, xy))
        attrs = dict(fs=FS, prefilter_hz=list(prefilter_hz), t0=0.0)
        save_day(step.path("days", "2024-01-01.h5"), names, x, np.ones((len(xy), x.shape[2]), bool), attrs)
    return names, cfg


def test_stations_too_far_apart_get_no_answer(tmp_path, noise):
    """No waves of the records are longer than 2.6 times the distances: the median of no angles stopped the command."""
    cfg = _cleaned(tmp_path, 100 * noise[0], noise[1], prefilter_hz=[0.1, 0.8])[1]
    api.run("orient", cfg)
    out = tmp_path / "out" / "5_orientation"
    got = np.genfromtxt(out / "data" / "orientation.csv", delimiter=",", names=True, dtype=None, encoding=None)
    assert (got["check"] == "too few stations near").all() and np.isnan(got["turn_deg"]).all()
    assert figure_made(out / "figures" / "orientation.png")


def test_the_median_of_the_neighbours_leaves_out_stations_without_an_answer():
    r = np.abs(np.subtract.outer(*2 * [np.array([0.0, 1.0, 2.1, 3.3, 9.0])]))
    assert O.neighbours(np.array([1.0, 50.0, 3.0, 2.0, np.nan]), r)[0] == pytest.approx(3)  # of 50, 3 and 2
    around = O.neighbours(np.array([1.0, np.nan, np.nan, np.nan, np.nan]), r)
    assert np.isnan(around[0]) and (around[1:] == 1).all()


def test_the_command_finds_the_wrong_instruments(tmp_path, noise):
    xy, x = noise
    names, cfg = _cleaned(tmp_path, xy, x)
    api.run("orient", cfg)
    out = tmp_path / "out" / "5_orientation"
    got = np.genfromtxt(out / "data" / "orientation.csv", delimiter=",", names=True, dtype=None, encoding=None)
    true = np.zeros(M)
    true[list(TURNED)] = list(TURNED.values())
    sound = np.setdiff1d(np.arange(M), [*REVERSED, DEAD])
    off = np.degrees(O.wrap(np.radians(got["turn_deg"] - true)))[sound]
    assert np.abs(off).max() < 6
    assert (np.abs(off) < 3 * got["error_deg"][sound] + 1).all()
    check = dict(zip(names, got["check"]))
    assert {n for n, c in check.items() if c} == {names[k] for k in (*TURNED, *REVERSED, DEAD)}
    assert all(check[names[k]] == "turned" for k in TURNED) and all(check[names[k]] == "reversed" for k in REVERSED)
    assert check[names[DEAD]] == "one channel weak or dead"
    assert figure_made(out / "figures" / "orientation.png")
    with h5py.File(out / "data" / "products.h5", "r") as h:
        near = h["r_over_wavelength"][0] < 0.2
        assert np.median(h["product"][0][near]) > 0.5
    with pytest.raises(ConfigError, match="data.wave: love"):
        api.run("orient", {**cfg, "data": {**cfg["data"], "wave": "rayleigh"}})


def test_the_figure_marks_only_the_stations_that_need_a_look(tmp_path):
    """Without any the empty column was read as numbers, and all stations were marked."""
    table = tmp_path / "orientation.csv"
    head = "station,lon,lat,turn_deg,error_deg,neighbours_deg,coherence,uneven,check\n"
    for check in ("", "turned"):
        rows = "A,1,2,0.5,1,0,1,0,\nB,1,2,40,1,0,1,0,%s\nC,1,2,nan,nan,nan,nan,nan,too few stations near\n" % check
        table.write_text(head + rows)
        station, at, turn, listed = orientation_figure.read(table)
        assert station.tolist() == ["A", "B", "C"] and at.tolist() == [[1, 2]] * 3
        assert turn[:2].tolist() == [0.5, 40] and np.isnan(turn[2])
        assert listed.tolist() == [False, check != "", True]
