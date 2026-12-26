"""The standard deviations of swant resolution --errors (swant.inversion.model_errors)."""

import io

import numpy as np

from swant.inversion import dsurf_disp96 as D
from swant.inversion import dsurf_kernels, dsurf_main
from swant.inversion import model_errors as E
from swant.inversion import resolution as R
from swant.inversion.dsurf_forward import forward
from tests.test_dsurf_forward import write_group_project

DEPTHS = np.array([0, 0.05, 0.1, 0.2, 0.4, 0.8])
VS = np.array([0.6, 0.9, 1.3, 1.8, 2.4, 3.0])


class Control:
    periods_all = periods_rc = np.array([0.2, 0.4, 0.8])
    wave, minthk = "rayleigh", 3


def velocity(depths, vs):
    return dsurf_kernels.phase_velocities(depths, vs[:, None, None], Control.periods_all, 3)[:, 0, 0]


def test_the_random_part_is_the_variance_by_station_and_by_pair():
    rng = np.random.default_rng(1)
    stations = np.array([(0, 1), (1, 0), (0, 2), (1, 2), (2, 3), (2, 3)])
    x = rng.normal(size=(4, len(stations)))
    direct = np.zeros(4)
    for i, a in enumerate(stations):
        for j, b in enumerate(stations):
            direct += x[:, i] * x[:, j] * bool(set(a) & set(b))
    pairs = sum(np.sum(x[:, list(k)], axis=1) ** 2 for k in ((0, 1), (2,), (3,), (4, 5)))
    np.testing.assert_allclose(E.random_variance(x, stations), np.maximum(direct, pairs))


def test_the_possible_steps_average_to_the_line_the_nodes_take():
    profiles, hat = E.step_profiles(DEPTHS)
    assert profiles.shape == (5, 4, 21)
    np.testing.assert_allclose(profiles.mean(axis=1), 0, atol=1e-12)
    np.testing.assert_allclose(hat @ DEPTHS, np.interp(np.arange(21) / 4, np.arange(6), DEPTHS))


def test_the_changes_of_velocity_are_those_of_changed_models():
    out = E.velocity_changes(DEPTHS, VS[:, None], Control, 1, 0.0)
    c = velocity(DEPTHS, VS)
    half = VS.copy()
    half[-1] += 0.02
    expected = (velocity(DEPTHS, half) - c) / 0.02 * (VS[-1] - VS[-2])
    np.testing.assert_allclose(out["half_space"][0, :, 0], expected, rtol=0.03, atol=2e-3)  # other layers
    v = VS.astype(np.float32)
    vp, rho = D.brocher(v)
    factor, both = (1.25 - 0.0663 * v).astype(np.float32), []
    for p in (vp * factor, vp / factor):
        n, *layers = D.refine(np.float32(3), DEPTHS.astype(np.float32), p, v, rho)
        both.append(np.zeros(3))
        D.surfdisp96(*layers, n, Control.periods_all, both[-1], 0, D._DC_FINE)
    np.testing.assert_allclose(out["vp"][0, :, 0], (both[0] - both[1]) / 2, atol=1e-9)
    assert (out["vp"] > 0).all()


def vp_change(depths, vs, t, vp_vs, faster, slower):
    """Half the difference of the velocities with these two Vp, by the root search with the smaller step."""
    v, both = vs.astype(np.float32), []
    for p in (faster, slower):
        n, *layers = D.refine(np.float32(3), depths.astype(np.float32), p, v, D.materials(v, vp_vs)[1])
        both.append(np.zeros(len(t)))
        D.surfdisp96(*layers, n, t, both[-1], 0, D._DC_FINER)
    assert (np.array(both) > 0).all()
    return (both[0] - both[1]) / 2


def test_a_root_missed_with_a_changed_vp_is_searched_again():
    depths, vs = np.array([0, 0.34, 0.48, 0.59, 0.74, 0.96]), np.array([1.0, 0.9, 1.1, 2.3, 2.7, 3.3])
    t = np.round(np.geomspace(0.05, 1.5, 12), 2)
    v = vs.astype(np.float32)
    vp, factor = D.brocher(v)[0], (1.25 - 0.0663 * v).astype(np.float32)
    found = E._vp_change(depths.astype(np.float32), v[:, None], np.float32(3), t, 0, 0.0)[:, 0]
    np.testing.assert_allclose(found, vp_change(depths, vs, t, 0.0, vp * factor, vp / factor), atol=1e-4)


def test_the_lower_vp_keeps_a_poisson_ratio_of_zero_or_more():
    v, t = VS.astype(np.float32), Control.periods_all
    factor = (1.25 - 0.0663 * v).astype(np.float32)
    lower = np.maximum(1.5 / factor, np.sqrt(2)).astype(np.float32) * v
    assert (lower / v > 1.5 / factor).any()
    found = E._vp_change(DEPTHS.astype(np.float32), v[:, None], np.float32(3), t, 0, 1.5)[:, 0]
    np.testing.assert_allclose(found, vp_change(DEPTHS, VS, t, 1.5, np.float32(1.5) * v * factor, lower), atol=1e-4)


def test_the_derivatives_by_velocity_are_those_of_the_rays(tmp_path):
    folder = write_group_project(tmp_path / "project")
    dsurf_main.run(folder, "DSurfTomo.in", screen=io.StringIO())
    system = R.final_system(str(folder), 1)
    project, m0, data, prior, (_, weight) = system
    c, m = project.control, project.measurements
    layers = c.nz - 1
    maps, columns = E.by_velocity(project, data, 1)
    phase = dsurf_kernels.phase_velocities(project.depths, project.vs, c.periods_all, c.minthk, nrc=1)
    one = np.zeros((*phase.shape, c.nz))
    one[..., 0] = 1  # dv / dVs: 1 for the uppermost node, 0 for the others
    rays = forward(project, np.float64, kernels=dsurf_kernels.Kernels(phase, one)).jacobian.toarray()[:, columns]
    rays *= (weight / np.sqrt(np.sum(weight.astype(float) ** 2)) / m.observed)[:, None]
    found = maps.toarray().reshape(len(rays), 2, -1)[np.arange(len(rays)), m.row_periods() - 1]
    assert np.count_nonzero(found) > 0.9 * np.count_nonzero(rays)  # but those without entries in data
    np.testing.assert_allclose(found[found != 0], rays[found != 0], rtol=1e-5)

    nodes = np.arange(0, m0.size, 7)
    _, _, gain = R.solve(data, prior, nodes, (layers, c.ny - 2, c.nx - 2))
    sd = E.deviations(system, gain, 1)
    assert sd.shape == (len(nodes), 5) and np.isfinite(sd).all() and (sd >= 0).all() and (sd[:, 1] > 0).any()
