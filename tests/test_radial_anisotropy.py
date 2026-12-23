"""Love waves of a radially anisotropic model (Vsh / Vsv = gamma of every node): velocities, partials and the
sensitivity matrix."""

import math

import numpy as np
import pytest

from swant.inversion import dsurf_disp96 as D
from swant.inversion import dsurf_forward, dsurf_input, dsurf_kernels
from swant.inversion.dsurf_slegn import slegn96_flat
from swant.inversion.dsurf_sregn import _prepare_flat_model, column_kernel_analytical

from .test_love import VS, Z, love_project

T = np.array([0.1, 0.2, 0.3, 0.5])
GAMMA = np.array([1.1, 1.05, 1.0, 0.95, 0.9, 1.1, 1.2, 1.1, 1.05])


def layers(*columns):
    return [np.array(c, np.float32) for c in columns]


def test_gamma_1_is_the_isotropic_code_bit_for_bit():
    z, vs, one = layers(Z, VS, np.ones(Z.size))
    for igr in (0, 1):
        for a, b in zip(
            D.column_roots(z, vs, 3.0, T, igr, 0.0, True), D.column_roots(z, vs, 3.0, T, igr, 0.0, True, one)
        ):
            assert np.array_equal(a, b)
    s, s1, sg = np.zeros((3, T.size, z.size))
    column_kernel_analytical(z, vs, np.float32(3), T, z.size - 1, s, 0, 0.0, True)
    column_kernel_analytical(z, vs, np.float32(3), T, z.size - 1, s1, 0, 0.0, True, one, sg)
    assert np.array_equal(s, s1) and np.all(sg[:, 0] > 0)


def test_an_anisotropic_layer_over_an_anisotropic_half_space():
    """tan(k h q1) = L2 q2 / (L1 q1), q1 = sqrt((c^2 / Vsh1^2 - 1) N1 / L1), q2 = sqrt((1 - c^2 / Vsh2^2) N2 / L2), in
    the flattened model: the period equation written with N and L, without the change of variables."""
    h, vsv, rho = 0.1, np.array([0.8, 2.0]), np.array([1.9, 2.4])
    gamma = np.array([1.15, 0.92])
    t = np.geomspace(0.05, 1.0, 12)
    c = np.zeros(t.size)
    D.surfdisp96(*layers((h, 0.0), 1.8 * vsv, vsv, rho), 2, t, c, 0, D._DC_FINE, True, *layers(gamma))
    flat = 6370 / (6370 - np.array([h / 2, h + 0.5]))
    vsh, low = vsv * gamma * flat, rho * flat**-5 * (vsv * flat) ** 2
    q1 = np.sqrt((c / vsh[0]) ** 2 - 1) * gamma[0]
    q2 = np.sqrt(1 - (c / vsh[1]) ** 2) * gamma[1]
    x = 2 * math.pi / t / c * h * q1
    assert np.all(x < math.pi / 2)  # the fundamental mode
    np.testing.assert_allclose(x, np.arctan2(low[1] * q2, low[0] * q1), atol=2e-4)


def test_partials_match_finite_differences():
    z, vs, gamma = layers(Z, VS, GAMMA)
    vp, rho = D.brocher(vs)
    n = z.size - 1
    fd, fd_gamma, s, s_gamma = np.zeros((4, T.size, z.size))
    cg = np.zeros(T.size)
    D._kernel_with_step(z, vs, vp, rho, np.float32(3), T, n, fd, 0, D._DC_FINE, cg, 0.0, True, gamma, fd_gamma)
    got, ok = column_kernel_analytical(z, vs, np.float32(3), T, n, s, 0, 0.0, True, gamma, s_gamma)
    assert ok
    np.testing.assert_allclose(got, cg, rtol=1e-6)
    assert np.abs(s - fd).max() <= 1e-3 * np.abs(fd).max()
    assert np.abs(s_gamma - fd_gamma).max() <= 1e-3 * np.abs(fd_gamma).max()


def test_the_two_terms_of_the_partials():
    """At a fixed period (and density) c grows as Vsh of the whole model, and as Vsv and Vsh together to the power c / U:
    w^2 I0 = k^2 I1 + I2 and U = I1 / (c I0)."""
    h, b, rho = layers([0.05, 0.1, 0.0], [0.9, 1.4, 2.2], [1.9, 2.1, 2.3])
    g = np.array([1.1, 0.95, 1.05], np.float32)
    c, cb, cg = np.zeros((3, 1))
    t = np.array([0.3])
    D._surfdisp96_with_phase(h, 1.8 * b, b, rho, 3, t, cg, c, cb, 0, D._DC_FINE, True, g)
    zd, _, zb, zrho, vtp, rtp = _prepare_flat_model(3, h, 1.8 * b, b, rho, True, g)[:6]
    dcdb, dcdr, dcdh = np.zeros((3, 3))
    slegn96_flat(3, zd, zb, zrho, vtp, rtp, t[0], c[0], dcdb, dcdr, dcdh)
    both, sh = float(np.sum(dcdb * g * b)), float(np.sum(dcdh * g * b))
    group = np.zeros(1)
    D.surfdisp96(h, 1.8 * b, b, rho, 3, t, group, 1, D._DC_FINE, True, g)
    np.testing.assert_allclose(sh, c[0], rtol=1e-4)
    np.testing.assert_allclose(both, c[0] ** 2 / group[0], rtol=2e-3)


@pytest.mark.parametrize("vs", [VS, np.array([1.5, 1.8, 1.8, 0.6, 0.6, 0.7, 2.0, 2.3, 2.5])])
def test_columns_are_told_apart_by_both_unknowns(vs):
    """Two columns with the same Vsv; the second model has a strong low-velocity channel (finite differences)."""
    z, t = 2 * Z, np.array([0.1, 0.3])
    vsv = np.broadcast_to(vs[:, None, None], (z.size, 3, 4)).copy()
    gamma = np.ones_like(vsv)
    gamma[:, 1, 2] = GAMMA
    k = dsurf_kernels.LazyKernels(z, vsv, t, 3, wave="love", gamma=gamma)
    k.ensure(np.ones((3, 4), bool))
    iso = dsurf_kernels.LazyKernels(z, vsv, t, 3, wave="love")
    iso.ensure(np.ones((3, 4), bool))
    assert np.array_equal(k.phase[:, 1, 1], iso.phase[:, 1, 1]) and np.array_equal(k.vs[:, 1, 1], iso.vs[:, 1, 1])
    assert np.all(k.phase[:, 1, 2] != iso.phase[:, 1, 2])
    for name, model in (("vs", 0), ("gamma", 1)):
        c = []
        for f in (0.99, 1.01):
            m = [vs.copy(), GAMMA.copy()]
            m[model][2] *= f
            c.append(D.column_phase(*layers(z, m[0]), np.float32(3), t, 0, 0.0, True, *layers(m[1])))
        step = 0.02 * (vs, GAMMA)[model][2]
        np.testing.assert_allclose(getattr(k, name)[:, 1, 2, 2], (c[1] - c[0]) / step, rtol=0.02, atol=1e-4)


def test_the_matrix_of_gamma_gives_the_change_of_the_travel_times(tmp_path):
    p = dsurf_input.read_project(love_project(tmp_path / "p"))
    c = p.control
    shape = p.vs.shape
    gamma = 1.0 + 0.1 * np.random.default_rng(1).random(shape)
    change = np.zeros(shape)
    change[:-1, 1:-1, 1:-1] = 0.01

    def times(g, derivatives=False):
        k = dsurf_kernels.LazyKernels(p.depths, p.vs, c.periods_rc, c.minthk, wave="love", gamma=g)
        return dsurf_forward.forward(p, np.float64, 1, k, derivatives)

    r = times(gamma, True)
    assert r.jacobian_gamma.shape == r.jacobian.shape
    linear = r.jacobian_gamma @ change[:-1, 1:-1, 1:-1].ravel()
    np.testing.assert_allclose(times(gamma + change).times - times(gamma - change).times, 2 * linear, rtol=0.03)
