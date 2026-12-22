"""Averaging kernels of lant resolution against dense algebra and known kernels."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

pytest.importorskip("numba")
from lant.inversion import resolution as R  # noqa: E402


def _system(n=60, m=90, seed=1):
    rng = np.random.default_rng(seed)
    g = rng.normal(size=(m, n)) * (rng.random((m, n)) < 0.2)
    p = 0.7 * (np.eye(n) - np.eye(n, k=1))
    return g, p, csr_matrix(g), csr_matrix(p)


def test_kernels_and_trace_are_those_of_the_inverse():
    g, p, data, prior = _system()
    inverse = np.linalg.inv(g.T @ g + p.T @ p)
    kernels, trace = R.solve(data, prior, np.array([0, 17, 59]), 2)
    np.testing.assert_allclose(kernels, (inverse @ g.T @ g)[[0, 17, 59]], atol=1e-10)
    assert trace == pytest.approx(np.trace(inverse @ g.T @ g), rel=1e-9)


def test_a_noise_free_estimate_is_the_truth_averaged_with_the_kernels():
    g, p, data, prior = _system()
    truth = np.random.default_rng(2).normal(size=60)
    estimate = np.linalg.solve(g.T @ g + p.T @ p, g.T @ (g @ truth))
    kernels, _ = R.solve(data, prior, np.arange(60))
    np.testing.assert_allclose(kernels @ truth, estimate, atol=1e-10)


def test_horizontal_resolution_of_a_gaussian_is_two_standard_deviations():
    x, y = np.meshgrid(np.arange(-10, 11) * 0.2, np.arange(-10, 11) * 0.2)
    r = np.hypot(x, y).ravel()
    assert R.horizontal_resolution(3 * np.exp(-0.5 * (r / 0.5) ** 2), r, 0.2) == pytest.approx(1.0, rel=1e-3)
    assert R.horizontal_resolution((r == 0).astype(float), r, 0.2) == 0.2


def test_depth_spread_of_a_boxcar_is_its_length():
    cells = np.full(10, 0.1)
    depths = 0.05 + 0.1 * np.arange(10)
    kernel = np.where((depths > 0.3) & (depths < 0.7), 0.1, 0.0)
    centre, thickness = R.depth_centre_and_thickness(kernel, cells, depths)
    assert centre == pytest.approx(0.5) and thickness == pytest.approx(0.4)
