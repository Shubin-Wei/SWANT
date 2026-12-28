"""Power spectral density of the records (swant.psd)."""

import h5py
import numpy as np
import pytest

from swant import psd
from swant.records import DAY

FS = 4.0


def test_level_of_white_noise_and_of_a_sine():
    """White noise of variance s^2 has the one-sided density 2 s^2 / fs at every frequency; a sine of amplitude a has the
    power a^2 / 2 in the interval of its frequency."""
    rng = np.random.default_rng(0)
    t = np.arange(int(DAY * FS)) / FS
    x = 3 * rng.standard_normal(t.size)
    f = psd.intervals(FS)
    level = np.median(psd.hourly(x, FS), axis=0)[f > 0.2]  # intervals of many Fourier frequencies: scatter about 0.1 dB
    np.testing.assert_allclose(level, 10 * np.log10(2 * 9 / FS), atol=0.3)
    k = 40
    sine = psd.hourly(100 * np.sin(2 * np.pi * f[k] * t), FS)[12]
    width = f[k] * (2 ** (0.5 / psd.PER_OCTAVE) - 2 ** (-0.5 / psd.PER_OCTAVE))
    assert np.argmax(sine) == k and abs(sine[k] - 10 * np.log10(100**2 / 2 / width)) < 0.3


def test_hours_with_gaps_and_two_components():
    rng = np.random.default_rng(1)
    x = rng.standard_normal((2, int(DAY * FS)))
    x[:, int(5 * 3600 * FS) : int(5.9 * 3600 * FS)] = np.nan  # most of the hour
    x[:, int(9.5 * 3600 * FS)] = np.nan  # one sample: the segments beside it remain
    level = psd.hourly(x, FS)
    assert np.flatnonzero(np.isnan(level).all(axis=1)).tolist() == [5] and np.isfinite(level[9]).all()
    power = [10 ** (psd.hourly(c, FS)[0] / 10) for c in x]
    np.testing.assert_allclose(10 ** (level[0] / 10), np.mean(power, axis=0), rtol=1e-6)


def test_files_of_the_days_are_joined_in_time(tmp_path):
    rng = np.random.default_rng(2)
    (tmp_path / "psd").mkdir()
    n = int(DAY * FS)
    for day, names, scale in (("2024-01-01", ["A", "B"], (1, 10)), ("2024-01-03", ["B"], (10,))):
        with h5py.File(tmp_path / (day + ".h5"), "w") as h:
            h["data"] = np.array([s * rng.standard_normal(n) for s in scale], np.float32)
            h["stations"] = np.array(names, "S")
            h.attrs["fs"] = FS
        psd.write_day(tmp_path / (day + ".h5"), str(tmp_path / "psd" / (day + ".h5")), 1)
    level, best = psd.levels(tmp_path / "psd", (0.1, 1.0))
    assert best == {"A": "2024-01-01", "B": "2024-01-01"}
    assert abs(level["B"] - level["A"] - 20) < 0.5 and psd.middle(level) == "A"
    t0, f, v = psd.read(tmp_path / "psd", ["A", "B"])
    assert t0 == np.datetime64("2024-01-01").astype("datetime64[s]").astype(int) and v.shape == (2, 72, f.size)
    has = np.isfinite(v).all(axis=2)
    assert has[0].tolist() == [True] * 24 + [False] * 48
    assert has[1].tolist() == [True] * 24 + [False] * 24 + [True] * 24


def test_no_spectra_of_a_day_whose_every_hour_has_gaps(tmp_path):
    raw = np.ones((1, int(DAY * FS)))
    raw[:, :: int(300 * FS)] = np.nan
    psd.write_spectra(tmp_path / "spectra.csv", "A", "2024-01-01", raw, FS, np.ones(int(DAY * FS)), FS)
    assert not (tmp_path / "spectra.csv").exists()


@pytest.mark.parametrize("fs", (0.075, 0.1, 0.3, 4.0))
def test_every_hour_at_rates_that_do_not_divide_a_segment(fs):
    """900 s at 0.075 Hz are 67.5 samples: the segments end within the day all the same."""
    x = np.random.default_rng(3).standard_normal(int(round(DAY * fs)))
    assert np.isfinite(psd.hourly(x, fs)).all()


def test_a_rate_too_low_for_the_segments_has_no_interval():
    assert psd.intervals(0.02).size == 0 and psd.hourly(np.ones(1728), 0.02).shape == (24, 0)


def test_station_noise_summary(tmp_path):
    for day, levels in (("2024-01-01", [0, 0, 0, 0, -20]), ("2024-01-02", [4, 4, 4, 4, -16])):
        with h5py.File(tmp_path / (day + ".h5"), "w") as h:
            h["stations"] = np.array(list("ABCDE"), "S")
            h["frequency_hz"] = [0.1, 1.0, 2.0]
            h["psd"] = np.broadcast_to(np.array(levels)[:, None, None], (5, 24, 3))
    out = tmp_path / "summary.csv"
    messages = []
    psd.write_station_summary(out, tmp_path, (0.1, 1.0), dict.fromkeys("ABCDEF", 48), messages.append)
    import csv

    with out.open() as fh:
        rows = {r["station"]: r for r in csv.DictReader(fh)}
    assert rows["E"]["relative_db"] == "-20.00"
    assert rows["E"]["day_mad_db"] == "2.97"
    assert rows["E"]["psd_hours"] == "48"
    assert rows["F"]["median_db"] == ""
    assert any("E:" in line for line in messages)
