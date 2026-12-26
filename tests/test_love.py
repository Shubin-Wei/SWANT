"""Love waves in the inversion: velocities, partials and projects.

tests/data/native_surfdisp96_love.npz: the layer models and periods of native_surfdisp96.npz run through DSurfTomo's
surfdisp96.f with iwave = 1 (the driver and compiler flags of test_surfdisp96_group)."""

import io
import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from swant.inversion import dsurf_disp96 as D
from swant.inversion import dsurf_input, dsurf_kernels, dsurf_main, project, start_model
from swant.inversion.dsurf_sregn import column_kernel_analytical
from swant.inversion.run import note_faster_than_half_space
from swant.inversion.start_model import depth_nodes, invert1d, phase_velocity

from .test_dsurf_forward import write_project

DATA = os.path.join(os.path.dirname(__file__), "data")
Z = np.array([0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30])
VS = np.array([0.8, 0.9, 1.02, 1.16, 1.30, 1.42, 1.65, 1.85, 2.30])


def test_velocities_equal_the_fortran_where_a_love_mode_exists():
    """Bit for bit below the Vs of the half-space; above it surfdisp96 returns zeros of the period equation that are
    no modes, and SWANT 0 for that and the longer periods."""
    z, love = (np.load(os.path.join(DATA, "native_surfdisp96%s.npz" % s)) for s in ("", "_love"))
    t = z["periods"]
    modes = 0
    for i, n in enumerate(z["nlayer"]):
        half_space = z["vs"][i, n - 1] * (1 + z["thk"][i, :n].sum() / 6370)
        for step, fine in ((D._DC, ""), (D._DC_FINE, "_fine")):
            trapped = np.logical_and.accumulate(love["phase" + fine][i] < half_space * (1 - 1e-6))
            modes += trapped.sum()
            for igr, key in ((0, "phase"), (1, "group")):
                cg = np.zeros(len(t))
                layers = (z[k][i, :n] for k in ("thk", "vp", "vs", "rho"))
                D.surfdisp96(*layers, int(n), t, cg, igr, step, True)
                assert np.array_equal(cg[trapped], love[key + fine][i][trapped]), (i, key + fine)
    assert modes > 2600  # of 2800


def test_a_layer_over_a_half_space():
    """tan(k h s1) = mu2 s2 / (mu1 s1), s1 = sqrt(c^2 / b1^2 - 1), s2 = sqrt(1 - c^2 / b2^2), in the flattened model."""
    h, b, rho = 0.1, np.array([0.8, 2.0]), np.array([1.9, 2.4])
    t = np.geomspace(0.05, 1.0, 12)
    c = np.zeros(t.size)
    f4 = [np.array(x, np.float32) for x in ((h, 0.0), 1.8 * b, b, rho)]
    D.surfdisp96(*f4, 2, t, c, 0, D._DC_FINE, True)
    flat = 6370 / (6370 - np.array([h / 2, h + 0.5]))
    b, mu = b * flat, rho * flat**-5 * (b * flat) ** 2
    s1, s2 = np.sqrt((c / b[0]) ** 2 - 1), np.sqrt(1 - (c / b[1]) ** 2)
    x = 2 * math.pi / t / c * h * s1
    assert np.all(x < math.pi / 2)  # the fundamental mode
    np.testing.assert_allclose(x, np.arctan2(mu[1] * s2, mu[0] * s1), atol=2e-4)


@pytest.mark.parametrize("igr,tol", [(0, 1e-3), (1, 3e-2)])
def test_partials_match_finite_differences(igr, tol):
    """The tolerance is that of the differences: the roots are found to 1e-6, which a group velocity multiplies."""
    z, t = Z.astype(np.float32), np.array([0.1, 1 / 7.5, 0.2, 0.25, 1 / 3])
    low = np.array([1.0, 0.95, 0.75, 0.85, 1.2, 1.4, 1.65, 1.9, 2.2])
    for vs in (VS, low):
        vs = vs.astype(np.float32)
        vp, rho = D.brocher(vs)
        expected, s = np.zeros((2, t.size, z.size))
        cg = np.zeros(t.size)
        D._kernel_with_step(z, vs, vp, rho, np.float32(3), t, z.size - 1, expected, igr, D._DC_FINE, cg, 0.0, True)
        got, analytical = column_kernel_analytical(z, vs, np.float32(3), t, z.size - 1, s, igr, 0.0, True)
        assert analytical
        np.testing.assert_allclose(got, cg, rtol=1e-6)
        assert np.abs(s - expected).max() <= tol * np.abs(expected).max()


def test_a_wave_guided_in_a_strong_low_velocity_channel_takes_finite_differences():
    z, t = (2 * Z).astype(np.float32), np.array([0.1, 0.3])
    vs = np.array([1.5, 1.8, 1.8, 0.6, 0.6, 0.7, 2.0, 2.3, 2.5], np.float32)
    s = np.zeros((t.size, z.size))
    assert not column_kernel_analytical(z, vs, np.float32(3), t, z.size - 1, s, 0, 0.0, True)[1]
    D.column_kernel(z, vs, np.float32(3), t, z.size - 1, s, love=True)
    c = [phase_velocity(z, vs * np.where(np.arange(z.size) == 4, f, 1), t, wave="love") for f in (0.99, 1.01)]
    np.testing.assert_allclose(s[:, 4], (c[1] - c[0]) / (0.02 * vs[4]), rtol=0.02)


def test_no_velocity_without_a_trapped_mode():
    fast_above = np.array([1.0, 1.5, 2.0, 2.5, 2.5, 2.5, 2.5, 2.5, 2.0])
    c = phase_velocity(3 * Z, fast_above, [0.05, 0.1, 3.0], wave="love")
    assert np.all(c[:2] > 0) and c[2] == 0
    # the inversion: the velocity of the half-space there (flattened as 0.5 km below its top), no partials
    k = dsurf_kernels.depth_kernels(3 * Z, fast_above[:, None, None], [0.05, 0.1, 3.0], 3, 1, False, wave="love")
    np.testing.assert_array_equal(k.phase[:2, 0, 0], c[:2])
    np.testing.assert_allclose(k.phase[2, 0, 0], 2.0 * (1 + 1.4 / 6370), rtol=1e-6)
    assert np.abs(k.vs[:2, 0, 0, :-1]).max(axis=1).min() > 0.1 and not k.vs[2, 0, 0].any()


def test_a_column_searched_again_starts_afresh():
    """No mode at the last period: the column is searched again with the smaller step, for the same velocities as a
    search with that step alone."""
    z = np.array([0, 0.1, 0.2, 0.4, 0.6, 1.0], np.float32)
    vs = np.array([1.1, 0.6, 1.8, 1.6, 1.6, 1.5], np.float32)
    t = np.array([0.2, 0.4, 0.6, 0.8, 1.0, 1.5, 2.0])
    vp, rho = D.materials(vs)
    n, *layers = D.refine(np.float32(3), z, vp, vs, rho)
    group = np.zeros(t.size)
    D.surfdisp96(*layers, n, t, group, 1, D._DC_FINER, True)
    assert group[-2] > 0 and group[-1] == 0
    np.testing.assert_array_equal(D.column_roots(z, vs, np.float32(3), t, 1, 0.0, True)[0], group)


def test_velocity_and_partials_are_continuous_at_the_cutoff():
    """Faster upper nodes: the velocity stops at the half-space, the partials fall to zero before it and equal the differences."""
    z = 5 * Z
    t, vs = np.array([1.0]), np.r_[np.linspace(1.8, 1.95, 8), 2.0]

    def kernels(x):
        v = vs * np.r_[np.full(8, x), 1]
        k = dsurf_kernels.depth_kernels(z, v[:, None, None], t, 3, 1, False, wave="love")
        return k.phase[0, 0, 0], k.vs[0, 0, 0, :8] @ vs[:8]

    x = np.linspace(1.0, 1.08, 81)
    c, slope = np.array([kernels(q) for q in x]).T
    beyond = np.flatnonzero(slope == 0)
    assert 20 < beyond[0] < 80 and np.array_equal(beyond, np.arange(beyond[0], 81))
    assert slope[0] > 1 and slope[beyond[0] - 1] < 0.35 * slope[0] and (np.diff(slope) <= 0).all()
    assert np.ptp(c[beyond]) == 0 and 0 <= c[beyond[0]] - c[beyond[0] - 1] < 5e-4
    middle = beyond[0] // 2
    np.testing.assert_allclose(slope[middle], (c[middle + 1] - c[middle - 1]) / (x[2] - x[0]), rtol=0.01)


def test_a_one_dimensional_inversion_recovers_the_model():
    t = np.geomspace(0.05, 0.5, 12)
    c = phase_velocity(Z, VS, t, wave="love")
    assert np.all(np.diff(c) > 0)  # always true for Love waves (U <= c)
    z = depth_nodes(np.c_[t, c])
    vs, pred, _ = invert1d(t, c, z, log=lambda text: None, wave="love")
    assert np.abs(pred / c - 1).max() < 0.015  # start_model.SMOOTH: a fit of about 1 %
    shallow = z <= (c * t).max() / 3
    np.testing.assert_allclose(vs[shallow], np.interp(z[shallow], Z, VS), rtol=0.08)


def love_project(folder):
    write_project(folder)
    for name, old, new in (
        ("surfdata.dat", " 2 0\n", " 1 0\n"),
        ("DSurfTomo.in", "2                                c: kmaxRc\n0.3 0.8\n", "0  c: kmaxRc\n"),
        ("DSurfTomo.in", "0                                c: kmaxLc\n", "2  c: kmaxLc\n0.3 0.8\n"),
    ):
        text = (folder / name).read_text()
        assert old in text
        (folder / name).write_text(text.replace(old, new))
    return folder


def test_projects_hold_the_wave(tmp_path):
    p = dsurf_input.read_project(love_project(tmp_path / "p"))
    assert p.control.wave == "love" and p.control.periods_all.tolist() == [0.3, 0.8]
    g = dict(nx=5, ny=6, goxd=30.0, gozd=100.0, dvxd=0.01, dvzd=0.01)
    settings = dict(
        weight=1.0, damping=0.1, vs_min=0.5, vs_max=4.0, iterations=1, outlier_mad=3.0, travel_times="waves"
    )
    both = dict(phase=[0.5, 1.0], group=[0.7])
    out = tmp_path / "DSurfTomo.in"
    project.write_control(out, g, 4, 3, settings, both, wave="love")
    c = dsurf_input.read_control(out)
    assert c.wave == "love" and c.travel_times == "waves"
    assert c.periods_rc.tolist() == [0.5, 1.0] and c.periods_rg.tolist() == [0.7]
    text = out.read_text().splitlines()
    at = next(i for i, line in enumerate(text) if "kmaxRc" in line)
    out.write_text("\n".join([*text[:at], "1  c: kmaxRc", "0.5", *text[at + 1 :]]))
    with pytest.raises(NotImplementedError, match="joint"):
        dsurf_input.read_control(out)
    records = [dict(sta1=(30.0, 100.0), sta2=(30.0, 100.01), index={(0, 1): 2.0, (1, 1): 1.9})]
    project.write_surfdata(records, tmp_path / "surfdata.dat", "love")
    heads = [ln.split()[-3:] for ln in (tmp_path / "surfdata.dat").read_text().splitlines() if ln[0] == "#"]
    assert heads == [["1", "1", "0"], ["1", "1", "1"]]


def test_an_update_without_a_love_mode_is_halved(tmp_path, monkeypatch):
    folder = love_project(tmp_path / "p")
    times = dsurf_main.forward
    calls = []

    def fail_once(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise dsurf_kernels.NoVelocity("no mode")
        return times(*args, **kwargs)

    monkeypatch.setattr(dsurf_main, "forward", fail_once)
    screen = io.StringIO()
    timings = dsurf_main.run(folder, "DSurfTomo.in", screen=screen)
    assert "update x 1 does not lower the objective: no mode" in screen.getvalue()
    assert " Love wave phase velocity depth kernel" in screen.getvalue() and timings[0]["step"] < 1


def test_paths_faster_than_the_half_space_do_not_stop_the_inversion(tmp_path):
    """Some columns have to become faster than the half-space, where they have no Love mode: they stay at its velocity,
    and the whole update is made (it was halved twice for their sake, for a residual of 6.8 instead of 5.5 %)."""
    folder = love_project(tmp_path / "p")
    z, _ = (folder / "MOD").read_text().split("\n", 1)
    rows = [" ".join(["%.4f" % v] * 7) for v in (1.9, 1.95, 2.0, 2.05) for _ in range(8)]
    (folder / "MOD").write_text("\n".join([z, *rows]) + "\n")
    timings = dsurf_main.run(folder, "DSurfTomo.in", screen=io.StringIO())
    assert timings[0]["step"] == 1
    first, last = (np.loadtxt(folder / name) for name in ("residualFirst.dat", "residualLast.dat"))
    rms = [np.sqrt(np.mean((r[:, 1] / r[:, 2] - 1) ** 2)) for r in (first, last)]
    assert rms[1] < 0.7 * rms[0]


def test_the_1d_inversion_keeps_the_half_space_faster_than_the_love_waves():
    # medians over paths that cross a slow basin: no 1-D model has this curve, and a free half-space sinks to 1.99
    t = np.array([0.1, 0.133333, 0.2, 0.25, 0.333333, 0.5, 0.666667])
    c = np.array([0.9625, 1.0089, 1.1170, 1.2032, 1.2832, 1.6653, 1.9951])
    z = depth_nodes(np.c_[t, c, c])
    vs, pred, _ = invert1d(t, c, z, log=lambda text: None, wave="love")
    exponent, at_1 = np.polyfit(np.log(c * t), np.log(c), 1)
    law = np.exp(at_1) * (4 * z[-1]) ** exponent
    assert vs[-1] >= law * (1 - 1e-6) and law > 1.15 * c.max()
    assert np.sqrt(np.mean((pred / c - 1) ** 2)) < 0.015


def test_a_low_average_at_the_longest_period_does_not_lower_the_half_space():
    lam, v = np.array([0.6, 0.8, 1.2, 1.6, 2.2]), np.array([2.0, 2.1, 2.25, 2.4, 2.39])
    none = np.zeros(5, bool)
    level = start_model.love_half_space(lam, v, none, 2.0)
    assert level > 1.1 * v.max()
    np.testing.assert_allclose(start_model.love_half_space(lam, 2 * lam**0.2, none, 2.0), 2 * 8**0.2)
    assert start_model.love_half_space(lam[:1], v[:1], none[:1], 2.0) == pytest.approx(2.0)


def test_velocities_no_model_over_the_half_space_can_fit_are_reported():
    said, numbers = [], {}
    step = SimpleNamespace(say=said.append, number=numbers.__setitem__)
    note_faster_than_half_space(step, np.array([2.0, 2.4, 2.6, 3.0]), 2.5)
    assert numbers == {"measured velocities faster than the half-space (%)": 50.0} and "50.0 %" in said[0]
    note_faster_than_half_space(step, np.array([2.0, 2.4]), 2.5)
    assert len(said) == 1


def test_a_1d_step_to_a_model_without_velocities_is_halved(monkeypatch):
    t = np.array([0.1, 0.2, 0.4])
    c = phase_velocity(Z, VS, t, wave="love")
    full = start_model.velocity
    seen = []

    def velocity(z, vs, *args):
        seen.append(vs)
        return np.zeros(t.size) if len(seen) == len(Z) + 2 else full(z, vs, *args)  # none for the first update

    monkeypatch.setattr(start_model, "velocity", velocity)
    invert1d(t, c, Z, log=lambda text: None, wave="love")
    start, tried, halved = seen[0], seen[len(Z) + 1], seen[len(Z) + 2]
    np.testing.assert_allclose(np.log(halved / start), np.log(tried / start) / 2, atol=1e-12)
