"""The reference curve against the phase velocity integrated from the group velocities (swant.reference_check)."""

import numpy as np

from swant import reference_check
from swant.reference import group_velocity

F = np.array([0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0])


def curve(f):
    """c = c0 f^-0.4, so that U = c / 1.4 exactly."""
    return 2.0 * f**-0.4


def pairs(spread=0.02, n=101):
    """c and U of pairs whose slownesses scatter by `spread` around the curve, and which values are accepted."""
    slow = 1 + spread * np.linspace(-1, 1, n)[:, None]
    ok = np.ones((n, len(F)), bool)
    return curve(F) / slow, ok, curve(F) / 1.4 / slow, ok


def check(reference, **kw):
    return reference_check.compare(F, reference, group_velocity(F, reference), *pairs(**kw))


def test_the_integral_gives_back_the_phase_velocity():
    t = check(curve(F))
    assert np.array_equal(t[:, 0], F)
    assert np.abs(t[:, 2] / curve(F) - 1).max() < 2e-3  # the trapezoidal rule on the measurement frequencies
    assert np.allclose(t[:, 3], curve(F)) and np.abs(t[:, 4]).max() < 0.2
    assert np.allclose(t[:, 5], 100 * 0.02 * 0.68, atol=0.02)  # half the 16-84 % range of the pairs, at every frequency


def test_a_wrong_shape_is_found_and_a_constant_wavenumber_is_not():
    bump = 1 + 0.12 * np.exp(-0.5 * (np.log(F / 1.6) / 0.3) ** 2)
    d = check(curve(F) * bump)[:, 4]
    assert abs(d.max() - 12) < 0.3 and F[np.argmax(d)] == 1.6
    # the measured c on the same wrong cycle as the reference: f / c off by a constant everywhere
    c, ok, u, ok_u = pairs()
    shifted = F / (F / c + 0.05)
    ref = np.median(shifted, axis=0)
    t = reference_check.compare(F, ref, group_velocity(F, ref), shifted, ok, u, ok_u)
    assert np.abs(t[:, 4]).max() < 0.2 and np.abs(t[:, 2] / curve(F) - 1).max() > 0.05


def test_gaps_are_bridged_and_the_anchor_needs_both_velocities():
    c, ok, u, ok_u = pairs()
    ok, ok_u = ok.copy(), ok_u.copy()
    ok_u[9:, 4:6] = False  # 9 pairs at 0.7 and 0.75 Hz
    ok[9:, 0] = False
    t = reference_check.compare(F, curve(F), curve(F) / 1.4, c, ok, u, ok_u)
    assert np.array_equal(t[:, 0], np.r_[F[1:4], F[6:]]) and np.abs(t[:, 4]).max() < 0.3
    ok_u[9:] = False
    assert reference_check.compare(F, curve(F), curve(F) / 1.4, c, ok, u, ok_u).shape == (
        0,
        len(reference_check.COLUMNS),
    )


def test_with_one_reference_per_pair_a_change_of_the_pairs_measured_is_no_difference():
    """Slow pairs measured at low frequency and fast ones at high frequency, all with their own true reference."""
    slow = 1 + 0.2 * np.linspace(-1, 1, 101)[:, None]
    c, u = curve(F) / slow, curve(F) / 1.4 / slow
    ok = np.abs(slow - 1.2 + 0.4 * np.linspace(0, 1, len(F))) < 0.1
    own = reference_check.compare(F, c, u, c, ok, u, ok)
    assert np.abs(own[:, 4]).max() < 0.05 and np.allclose(own[:, 1], curve(F))
    one = reference_check.compare(F, curve(F), curve(F) / 1.4, c, ok, u, ok)
    assert np.abs(one[:, 4]).max() > 5


def test_the_warning_needs_the_limit_and_the_reference_error():
    def line(offset, spread):
        said = []
        reference_check.report(check(curve(F) * (1 + offset * (F == 1.6)), spread=spread), 0.1, said.append)
        return said[0]

    assert not line(0.08, 0.02).startswith("WARNING")  # with the limit of 1.4 %: below 10 %
    found = line(0.09, 0.02)
    assert found.startswith("WARNING") and "+9.0 %" in found and "allowed at 1.6 Hz" in found
    assert not line(0.12, 0.3).startswith("WARNING")  # the pairs differ by more
    said = []
    reference_check.report(np.empty((0, len(reference_check.COLUMNS))), 0.1, said.append)
    assert "not checked" in said[0]


def test_the_table_holds_the_check(tmp_path):
    path = tmp_path / "reference_check.csv"
    reference_check.write_csv(path, check(curve(F)))
    a = np.genfromtxt(path, delimiter=",", names=True)
    assert a.dtype.names == reference_check.COLUMNS and np.allclose(a["frequency_hz"], F)


def test_the_log_names_the_pairs_that_leave_the_reference_by_cycles():
    freqs, dist = np.array([1.0, 2.0, 4.0]), np.array([[10.0], [10.0], [10.0], [10.0]])
    want = np.array([[0.1, 0.2, 0.3], [0.2, -0.6, 0.4], [0.3, 0.7, 1.2], [np.nan] * 3])
    c = 1 / (1 / 2.0 + want / (freqs * dist))
    ok = np.isfinite(want)
    ok[2, 0] = False
    off = reference_check.cycles_off(freqs, np.full(3, 2.0), c, ok, dist)
    np.testing.assert_allclose(off[ok], want[ok])
    assert np.isnan(off[~ok]).all()
    said = []
    reference_check.report_cycles(freqs, off, list("ABCD"), list("EFGH"), said.append)
    assert "2 of 3 pairs reach half a cycle or more, 1 a whole cycle or more" in said[0]
    assert said[0].endswith("C-G +1.20 at 4 Hz, B-F -0.60 at 2 Hz, A-E +0.30 at 4 Hz")
    reference_check.report_cycles(freqs, np.full((2, 3), np.nan), "AB", "CD", said.append)
    assert len(said) == 1


def test_phase_scatter_uses_accepted_values_and_each_pairs_reference():
    reference = np.array([[2, 3, 4], [3, 2, 4], [4, 2, 4], [2, 3, 4]], float)
    dev = np.array([[-1, -3, 0], [0, 0, 0], [1, 3, 0], [100, 100, 0]], float)
    c = reference * (1 + dev / 100)
    ok = np.array([[True, True, False]] * 3 + [[False, False, False]])
    said = []
    reference_check.report_phase_scatter(reference, c, ok, 0.1, said.append)
    assert "median 2.97 %, maximum 4.45 %" in said[0]
    assert "disp.reference_error = 10.00 %" in said[0] and "scatter is biased low" in said[0]
    said.clear()
    reference_check.report_phase_scatter(reference[0], reference, np.zeros_like(ok), 0.1, said.append)
    assert "no accepted values with a reference" in said[0]
