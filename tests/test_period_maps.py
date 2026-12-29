"""Velocity maps of single periods (swant maps): a map of constant gradient, whose travel times have a formula, comes
back with its resolution, and the spline between the coefficients and the values at the nodes."""

import numpy as np
import pytest
from scipy.interpolate import BSpline

from swant.inversion import lcurve, period_maps
from swant.inversion import project as P

KY = P.KM_PER_DEG
KX = KY * np.cos(np.radians(40.0))


@pytest.fixture(scope="module")
def gradient(tmp_path_factory):
    """The inversion of the exact times between 5 x 5 stations 5 km apart in v = 2 + 0.05 x km/s, x to the east: a ray
    is an arc of a circle and T = acosh(1 + g^2 d^2 / (2 v1 v2)) / g."""
    x, y = (a.ravel() for a in np.meshgrid(5.0 * np.arange(5), 5.0 * np.arange(5)))
    v, g = 2.0 + 0.05 * x, 0.05
    places = [(round(40.0 + b / KY, 6), round(117.0 + a / KX, 6)) for a, b in zip(x, y)]
    records = []
    for i, j in zip(*np.triu_indices(len(x), 1)):
        d = np.hypot(x[i] - x[j], y[i] - y[j])
        time = np.arccosh(1 + (g * d) ** 2 / (2 * v[i] * v[j])) / g
        records.append(dict(sta1=places[i], sta2=places[j], on_map={("phase", 2.0): d / time}))
    v0 = float(np.median([r["on_map"]["phase", 2.0] for r in records]))
    pdir = str(tmp_path_factory.mktemp("maps") / "work")
    inv = dict(damping=0.01, iterations=20, outlier_mad=3.0, travel_times="rays")
    updates = period_maps.invert(pdir, records, "phase", 2.0, v0, P.grid(places, 1.0), inv, 0.1, "rayleigh", 2)
    return pdir, np.array(places)[:, ::-1], updates


def test_the_map_of_exact_travel_times_is_the_true_one(gradient):
    pdir, stations, updates = gradient
    lon, lat, _, v, dws = period_maps.velocities(pdir)
    inside = period_maps.under_array(lon, lat, stations, False, 1.0)
    true = 2.0 + 0.05 * (lon - 117.0) * KX
    assert np.median(np.abs(v / true - 1)[inside]) < 0.003 and np.abs(v / true - 1)[inside].max() < 0.03
    assert (dws[inside] > 0).mean() > 0.95 and updates
    assert np.sqrt(np.mean(lcurve.residuals(pdir)[0] ** 2)) < 0.003


def test_the_resolution_is_finer_inside_the_array_than_at_its_corner(gradient):
    pdir, stations, _ = gradient
    lon, lat = period_maps.velocities(pdir)[:2]
    xy = np.c_[(lon - 117.0) * KX, (lat - 40.0) * KY]
    nodes = period_maps.under_array(lon, lat, stations, False, 1.0)
    matrix = period_maps.resolution_matrix(pdir, 2)
    across, offset = period_maps.resolutions(matrix, xy, nodes, 1.0, 2).T
    assert np.isfinite(across[nodes]).all() and np.isnan(np.delete(across, nodes)).all()
    middle, corner = (np.argmin(np.hypot(*(xy - p).T)) for p in ((10.0, 10.0), (0.5, 0.5)))
    assert 1.0 <= across[middle] < 5.0 and offset[middle] < offset[corner]  # below the distance of the stations
    assert abs(matrix[middle].sum() - 1) < 0.05  # a uniform change is recovered


def test_spline_values_are_those_of_the_cubic_b_spline():
    c = np.random.default_rng(0).standard_normal((5, 6))
    got = (period_maps.spline_values(5, 6) @ c.ravel()).reshape(5, 6)
    padded = np.pad(c, 1)  # the coefficients around the inner nodes, fixed (at the reference)
    for axis in (0, 1):
        n = padded.shape[axis]
        padded = BSpline(np.arange(n + 4) - 2.0, padded, 3, axis=axis)(np.arange(1, n - 1))
    np.testing.assert_allclose(got, padded, atol=1e-12)


def test_the_nodes_of_a_line_are_those_beside_a_station():
    lon, lat = (a.ravel() for a in np.meshgrid(117.0 + np.arange(5) / KX, 40.0 + np.arange(5) / KY, indexing="ij"))
    line = np.array([[117.0, 40.0], [117.0 + 4 / KX, 40.0]])
    assert period_maps.under_array(lon, lat, line, True, 1.01).tolist() == [0, 1, 5, 15, 20, 21]


def test_map_errors_propagate_through_spline(gradient):
    from swant.inversion import model_errors, resolution

    pdir, stations, _ = gradient
    lon, lat = period_maps.velocities(pdir)[:2]
    nodes = period_maps.under_array(lon, lat, stations, False, 1.0)[::10]
    matrix, sigma = period_maps.resolution_matrix(pdir, 2, nodes)
    project, _, data, prior, (times, weight) = resolution.final_system(pdir, 2, kernels=period_maps.map_kernels)
    c = project.control
    shape = (1, c.ny - 2, c.nx - 2)
    spline = period_maps.spline_values(*shape[1:])
    _, _, gain = resolution.solve(data, prior, np.arange(data.shape[1]), shape, 2)
    observed = project.measurements.observed.astype(float)
    r = weight / np.linalg.norm(weight.astype(float)) * (observed - times) / observed
    want = model_errors.random_variance((spline[nodes] @ gain) * r, model_errors.row_stations(project.measurements))
    np.testing.assert_allclose(sigma[nodes] ** 2, want, rtol=1e-6)
    assert np.isnan(np.delete(sigma, nodes)).all()
    np.testing.assert_array_equal(matrix, period_maps.resolution_matrix(pdir, 2))


def test_clustered_variance_equals_ungrouped_gain():
    from scipy.linalg import cho_factor, cho_solve
    from scipy.sparse import csr_matrix

    from swant.inversion import model_errors

    rng = np.random.default_rng(71)
    data = csr_matrix(rng.normal(size=(8, 20)).astype(np.float32))
    normal = (data.T.astype(float) @ data).toarray() + np.eye(20)
    factor = cho_factor(normal)
    spline = period_maps.spline_values(4, 5)[[1, 6, 12, 19]]
    residual = rng.normal(size=8)
    # Repeated and reversed pairs exercise the pair subtraction as well as the station sums.
    stations = np.array([[0, 1], [2, 0], [1, 0], [1, 2], [2, 3], [0, 2], [3, 1], [2, 1]])
    effects = (data @ cho_solve(factor, spline.toarray().T)).T * residual
    want = model_errors.random_variance(effects, stations)
    got = period_maps.clustered_variance(factor, data, spline, residual, stations)
    np.testing.assert_allclose(got, want, rtol=1e-13)
