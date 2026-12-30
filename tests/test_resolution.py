"""Averaging kernels of swant resolution against dense algebra and known kernels."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

pytest.importorskip("numba")
from swant.inversion import resolution as R  # noqa: E402
from swant.inversion.block_solver import GridCholesky  # noqa: E402
from swant.inversion.model_regularization import Regularization  # noqa: E402


def _system(n=60, m=90, seed=1):
    rng = np.random.default_rng(seed)
    g = rng.normal(size=(m, n)) * (rng.random((m, n)) < 0.2)
    p = 0.7 * (np.eye(n) - np.eye(n, k=1))
    return g, p, csr_matrix(g), csr_matrix(p)


def test_kernels_and_trace_are_those_of_the_inverse():
    g, p, data, prior = _system()
    inverse = np.linalg.inv(g.T @ g + p.T @ p)
    kernels, trace, gain = R.solve(data, prior, np.array([0, 17, 59]), (1, 10, 6), 2)
    np.testing.assert_allclose(kernels, (inverse @ g.T @ g)[[0, 17, 59]], atol=1e-10)
    np.testing.assert_allclose(gain, (inverse @ g.T)[[0, 17, 59]], atol=1e-10)
    assert trace == pytest.approx(np.trace(inverse @ g.T @ g), rel=1e-9)


def test_model_space_matches_data_space_when_data_outnumber_parameters():
    g, p, data, prior = _system(n=40, m=100, seed=5)
    nodes = np.array([0, 7, 19, 39])
    inverse = np.linalg.inv(g.T @ g + p.T @ p)
    kernels, trace, gain = R.solve(data, prior, nodes, (1, 8, 5), 2)
    np.testing.assert_allclose(kernels, (inverse @ g.T @ g)[nodes], atol=1e-10)
    np.testing.assert_allclose(gain, (inverse @ g.T)[nodes], atol=1e-10)
    assert trace == pytest.approx(np.trace(inverse @ g.T @ g), rel=1e-10)
    k2, t2, g2 = R.solve(data, prior, nodes, (1, 8, 5), 2, need_gain=False)
    assert g2 is None
    np.testing.assert_allclose(k2, kernels, atol=0, rtol=0)
    assert t2 == trace


def test_a_noise_free_estimate_is_the_truth_averaged_with_the_kernels():
    g, p, data, prior = _system()
    truth = np.random.default_rng(2).normal(size=60)
    estimate = np.linalg.solve(g.T @ g + p.T @ p, g.T @ (g @ truth))
    kernels, _, _ = R.solve(data, prior, np.arange(60), (1, 10, 6))
    np.testing.assert_allclose(kernels @ truth, estimate, atol=1e-10)


@pytest.mark.parametrize("shape", [(3, 5, 4), (3, 4, 6)])
def test_grid_cholesky_solves_the_smoothing_matrix(shape):
    nz, ny, nx = shape
    reg = Regularization(nx, ny, nz, np.linspace(1, 3, nz * ny * nx), 0.5, 0.03, depths=np.array([0, 0.1, 0.3, 0.6]))
    rows, cols, values, _ = reg.rows(reg.m0, 0)
    prior = csr_matrix((values.astype(float), (rows, cols)), shape=(reg.row_count(), reg.n))
    matrix = prior.T @ prior
    b = np.random.default_rng(3).normal(size=(reg.n, 7))
    np.testing.assert_allclose(GridCholesky(matrix, shape).solve(b), np.linalg.solve(matrix.toarray(), b), rtol=1e-8)


def test_horizontal_resolution_of_a_gaussian_is_two_standard_deviations():
    x, y = np.meshgrid(np.arange(-10, 11) * 0.2, np.arange(-10, 11) * 0.2)
    r = np.hypot(x, y).ravel()
    assert R.horizontal_resolution(3 * np.exp(-0.5 * (r / 0.5) ** 2), r, 0.2) == pytest.approx(1.0, rel=1e-3)
    assert R.horizontal_resolution((r == 0).astype(float), r, 0.2) == 0.2


def test_the_centre_offset_is_the_shift_of_the_kernel_from_its_node():
    x, y = np.meshgrid(np.arange(-15, 16) * 0.2, np.arange(-15, 16) * 0.2)
    xy = np.c_[x.ravel(), y.ravel()]
    node = int(np.argmin(np.hypot(*xy.T)))
    kernel = np.exp(-0.5 * (np.hypot(*(xy - (0.6, -0.8)).T) / 0.3) ** 2)
    shape = R.summarize(np.r_[0.5 * kernel, 0.5 * kernel], node, (2, 31, 31), xy, np.ones(2), 0.2)
    assert shape[1] == pytest.approx(1.0, abs=1e-6)


def test_depth_spread_of_a_boxcar_is_its_length():
    cells = np.full(10, 0.1)
    kernel = np.where((np.arange(10) > 2) & (np.arange(10) < 7), 0.1, 0.0)  # from 0.3 to 0.7
    centre, thickness = R.depth_centre_and_thickness(kernel, cells)
    assert centre == pytest.approx(0.5) and thickness == pytest.approx(0.4)


def test_the_cells_of_uneven_nodes_reach_from_the_surface_to_the_middles_of_the_intervals():
    depths = np.array([0, 0.1, 0.3, 0.8, 1.5])
    cells = np.diff(np.r_[0, 0.5 * (depths[:-1] + depths[1:])])
    kernel = np.where(depths[:-1] < 0.8, cells, 0.0)  # an average over the cells of the first three nodes: 0-0.55 km
    centre, thickness = R.depth_centre_and_thickness(kernel, cells)
    assert centre == pytest.approx(0.275) and thickness == pytest.approx(0.55)
