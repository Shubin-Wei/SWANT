"""The phase time of a pair against the sum of its two legs (swant.leg_check)."""

import numpy as np
import pytest

from swant import leg_check
from swant.geo import geodesic_km

F = np.array([1.0, 2.0])


def line(offset=0.0, n=8):
    """All pairs of n stations 1 km apart going east, every other one `offset` km to the north -> positions, length."""
    lon, lat = np.arange(n) / 111.3195, np.where(np.arange(n) % 2, offset / 110.574, 0)
    i, j = np.triu_indices(n, 1)
    return np.c_[lon[i], lat[i], lon[j], lat[j]], geodesic_km(lon[i], lat[i], lon[j], lat[j])[0][:, None]


def test_right_times_agree_and_a_wrong_cycle_is_found():
    stations, length = line()
    c = np.full((len(length), 2), 2.0)
    t = leg_check.table(F, stations, length, c)
    assert np.array_equal(t[:, 1:3], [[28, 21]] * 2)  # the 7 pairs of neighbours have no station between them
    assert np.abs(t[:, 3:]).max() < 1e-6
    longest = np.argmax(length)
    c[longest, 1] = 1 / (1 / 2.0 + 1 / (2.0 * length[longest, 0]))  # one cycle more at 2 Hz
    t = leg_check.table(F, stations, length, c)
    assert t[0, 5] == 0 and t[1, 5] == pytest.approx(100 / 21)


def test_cycles_wrong_in_proportion_to_the_distance_cancel():
    stations, length = line()
    cycles = np.round(length)  # one cycle per km
    t = leg_check.table(F, stations, length, length / (length / 2.0 + cycles / F))
    assert np.abs(t[:, 5]).max() == 0


def test_the_detour_is_taken_off_and_stations_off_the_line_are_left_out():
    c = np.full((28, 2), 2.0)
    stations, length = line(0.015)
    t = leg_check.table(F, stations, length, c)
    assert np.array_equal(t[:, 2], [21, 21]) and np.abs(t[:, 4]).max() < 1e-9
    stations, length = line(0.1)  # 5.7 degrees seen from 1 km
    assert np.all(leg_check.table(F, stations, length, c)[:, 2] < 21)


def test_length_along_the_ground():
    stations, length = line()
    ground = length * [1.0, 1.3]  # the velocities belong to the lengths at their frequency
    assert np.abs(leg_check.table(F, stations, ground, np.full(ground.shape, 2.0))[:, 4]).max() < 1e-6


def test_report_and_file(tmp_path):
    stations, length = line()
    c = np.full((len(length), 2), 2.0)
    told = []
    leg_check.report(leg_check.table(F, stations, length, c), told.append)
    assert told[0].startswith("phase times") and "0.0 % of the 42" in told[0]
    c[length[:, 0] > 5.5, 1] = 1.7
    leg_check.report(leg_check.table(F, stations, length, c), told.append, "ADVICE")
    assert told[1].startswith("WARNING") and "at 2 Hz" in told[1] and "ADVICE" in told[1]
    few = leg_check.table(F, *(x[:12] for x in (stations, length, c)))
    leg_check.report(few, told.append)
    assert "cannot be checked" in told[2] and "%" not in told[2]
    leg_check.write_csv(tmp_path / "t.csv", few)
    lines = (tmp_path / "t.csv").read_text().splitlines()
    assert lines[0] == leg_check.COLUMNS and lines[1].endswith(",,,")
    leg_check.report(leg_check.table(F, stations, length, np.full(c.shape, np.nan)), told.append)
    assert len(told) == 3


def test_rows_of_a_table_give_the_same():
    stations, length = line()
    c = 2 + 0.3 * np.random.default_rng(1).random((len(length), 2))
    c[3, 0] = np.nan
    rows = [
        dict(sta1="A%d" % q, sta2="B%d" % q, dist_km=length[q, 0], frequency_hz=f, period_s=1 / f)
        | dict(zip(("lon1", "lat1", "lon2", "lat2"), stations[q]))
        | {"c_kms": None if np.isnan(c[q, k]) else c[q, k]}
        for q in range(len(c))
        for k, f in enumerate(F)
    ]
    expected = leg_check.table(F, stations, length, c)
    assert np.allclose(leg_check.table(*leg_check.of_rows(rows)), expected)
    group_only = leg_check.table(*leg_check.of_rows([r | {"c_kms": None} for r in rows]))
    assert group_only.shape == (0, 6)
