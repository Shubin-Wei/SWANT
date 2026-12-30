"""Travel times of waves on phase-velocity maps (inversion/waves.py)."""

import numpy as np
import pytest
from scipy.special import h1vp, hankel1, jv, jvp

from swant.inversion import dsurf_forward, dsurf_input, waves
from swant.inversion.dsurf_bspline import gridder
from swant.inversion.dsurf_kernels import Kernels

R, C, SPACING = 6371.0, 1.8, 0.5  # km, km/s, km
N = 30  # spline nodes in each direction
D = SPACING / R
GOX, GOZ = np.pi / 2 - (N - 3) / 2 * D, 2.0  # the map lies across the equator, flat to 1e-6


def station(x, y):
    """x (south) and y (east), km from the centre of the map."""
    return np.pi / 2 + x / R, GOZ + (N - 3) / 2 * D + y / R


def times(coefficients, source, receiver, period=1.0, near=None):
    fine = gridder(np.float64, coefficients, 8, 8)
    task = (coefficients, fine, period, np.array(source), np.array(receiver), near)
    return next(waves.phase_times([task], (GOX, GOZ, D, D), R, (8, 8, 8), 1))


def test_uniform_map():
    ends = [station(0, 5.4), station(3, 2), station(-4, 4)]
    t, derivative = times(np.full((N, N), C), [station(0, -5.4)] * 3, ends)
    distance = np.hypot([0, 3, -4], [10.8, 7.4, 9.4])
    assert np.abs(t - distance / C).max() < 0.002  # periods
    # 1 % faster everywhere: 1 % earlier
    assert derivative.sum((1, 2)) == pytest.approx(-distance / C**2, rel=0.03)


def test_the_cycle_is_that_next_to_the_observed_time():
    pair = [station(0, -5.4)], [station(0, 5.4)]
    first, later, same = (
        times(np.full((N, N), C), *pair, near=near)[0][0] for near in (None, np.array([7.1]), np.array([6.3]))
    )
    assert same == pytest.approx(first, abs=1e-6) and later - first == pytest.approx(1, abs=1e-3)


def test_derivative_is_that_of_the_times(monkeypatch):
    monkeypatch.setattr(waves, "alpha_for_freqs", lambda *a, **k: np.array([1e12]))  # no window
    monkeypatch.setattr(waves, "spacing", lambda c, period: (C * period, C * period / 10))  # one grid for all maps
    rng = np.random.default_rng(0)
    v = C * (1 + 0.2 * rng.uniform(-1, 1, (N, N)))
    ends = [station(0, 5.4), station(3, 2), station(-4, 4)]
    change = 1e-4 * rng.normal(size=v.shape)
    derivative = times(v, [station(0, -5.4)] * 3, ends)[1]
    plus, minus = (times(v + s * change, [station(0, -5.4)] * 3, ends)[0] for s in (1, -1))
    assert (derivative * change).sum((1, 2)) == pytest.approx((plus - minus) / 2, rel=1e-4)


def test_derivative_is_the_kernel_of_zhou_et_al(monkeypatch):
    """Zhou, Dahlen & Nolet (2004), eq. 6.3, flat and with an isotropic source, on the uniform map."""
    monkeypatch.setattr(waves, "alpha_for_freqs", lambda *a, **k: np.array([1e12]))
    length = 10.8
    derivative = times(np.full((N, N), C), [station(0, -length / 2)], [station(0, length / 2)])[1][0]
    h = C / 40
    g = np.arange(-6.7, 6.7, h) + h / 2
    x, y = (v.ravel() for v in np.meshgrid(g, g))
    r1, r2, k = np.hypot(x, y + length / 2), np.hypot(x, y - length / 2), 2 * np.pi / C
    phase = -2 * k**2 * np.sin(k * (r1 + r2 - length) + np.pi / 4) / np.sqrt(8 * np.pi * k * r1 * r2 / length)
    middle = (N - 3) / 2 + 1
    spline = waves.interpolation(y / SPACING + middle, x / SPACING + middle, (N, N), waves.cubic_spline)
    expected = (spline.T @ (phase / (2 * np.pi * C) * h * h)).reshape(N, N)
    inside = slice(5, -5)
    a, b = derivative[inside, inside].ravel(), expected[inside, inside].ravel()
    assert np.corrcoef(a, b)[0, 1] > 0.999
    assert a @ b / (b @ b) == pytest.approx(1, abs=0.03)


def cylinder_delay(x, y, radius, inside, source):
    """Exact phase (cycles) that a cylinder of velocity `inside` adds at (x, y): a line source at (0, -source)."""
    k0, k1, n = 2 * np.pi / C, 2 * np.pi / inside, np.arange(-25, 26)
    a, b, da, db = jv(n, k0 * radius), jv(n, k1 * radius), jvp(n, k0 * radius), jvp(n, k1 * radius)
    h, dh = hankel1(n, k0 * radius), h1vp(n, k0 * radius)
    scattered = -(k0 * da * b - k1 * a * db) / (k0 * dh * b - k1 * h * db)
    angle = np.arctan2(x, -y)  # from the source side
    waves_out = hankel1(n, k0 * np.hypot(x, y)) * np.exp(1j * n * angle)
    total = np.sum(scattered * hankel1(n, k0 * source) * waves_out)
    return np.angle(1 + total / hankel1(0, k0 * np.hypot(x, y + source))) / (2 * np.pi)


def test_delay_of_a_small_body_is_the_exact_one():
    """A cylinder one wavelength across, 5 % slow: about half the delay of the ray through its centre."""
    at = (np.arange(N) - (N - 3) / 2 - 1) * SPACING
    u = np.linspace(-0.5, 0.5, 21) * SPACING
    share = np.mean([np.hypot(at[:, None] + p, at + q) < C / 2 for p in u for q in u], axis=0)
    v = 1 / (1 / C + share * (1 / (0.95 * C) - 1 / C))
    ends = [(0, 5.4), (1.5, 5.4), (-3, 4)]
    uniform, slow = (times(m, [station(0, -5.4)] * 3, [station(*e) for e in ends])[0] for m in (0 * v + C, v))
    # the splines through these values widen the body: the exact solution for a disc of the same area and moment
    smooth = gridder(np.float64, v, 8, 8)[1:, 1:]
    area = np.sum(1 / smooth - 1 / C) / (1 / (0.95 * C) - 1 / C) * (SPACING / 8) ** 2
    exact = [cylinder_delay(x, y, np.sqrt(area / np.pi), 0.95 * C, 5.4) for x, y in ends]
    assert slow - uniform == pytest.approx(exact, abs=0.002)
    assert 0.35 < (slow - uniform)[0] / (0.05 / 0.95) < 0.6


def project(travel_times):
    """Phase times at one period and group times at another between four stations."""
    period = np.array([1.0])
    control = dsurf_input.Control(
        "", N, N, 2, 90 - np.degrees(GOX), np.degrees(GOZ), *[np.degrees(D)] * 2, 4, 2, 0.0, period, periods_rg=period
    )
    control.travel_times = travel_times
    points = [station(0, -5), station(0, 5), station(4, 1), station(-4, 0)]
    x, z = np.array(points).T
    block, source, receiver = np.array([(k, s, s + 1 + r) for k in range(2) for s in range(3) for r in range(3 - s)]).T
    observed = np.zeros(12, np.float32)
    m = dsurf_input.Measurements(
        np.tile(x, (2, 1)),
        np.tile(z, (2, 1)),
        np.ones((2, 4), int),
        np.tile([3, 2, 1, 0], (2, 1)),
        np.array([3, 3]),
        np.array([[0, 3, 5, 0], [6, 9, 11, 0]]),
        block,
        source,
        x[receiver],
        z[receiver],
        observed,
        observed,
    )
    return dsurf_input.Project(control, m, np.array([0.0, 1.0]), None)


def test_forward_takes_waves_for_the_phase_only():
    v = np.full((2, N, N), C)
    v[:, 14:16, 14:16] *= 0.8
    partials = np.zeros((2, N, N, 2))
    partials[..., 0] = 1
    rays, of_waves = (
        dsurf_forward.forward(project(name), np.float64, 2, Kernels(v, partials)) for name in ("rays", "waves")
    )
    assert np.array_equal(rays.times[6:], of_waves.times[6:])  # group
    assert (rays.jacobian[6:] != of_waves.jacobian[6:]).nnz == 0
    assert np.abs(rays.times[:6] - of_waves.times[:6]).max() > 0.01
    assert np.diff(of_waves.jacobian.indptr)[0] > np.diff(rays.jacobian.indptr)[0]  # wider than the ray
