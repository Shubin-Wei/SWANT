import numpy as np

from swant.disp_qc import ray_matrix, reject_phase_outliers
from swant.dispersion import REASONS
from swant.geo import geodesic_km


def test_coarse_ray_weights_integrate_constant_slowness():
    start = np.array([[0.0, 0.0], [0.5, 0.5], [0.0, 0.0]])
    end = np.array([[2.0, 2.0], [1.0, 1.0], [0.0, 2.0]])
    distances = np.linalg.norm(end - start, axis=1)
    matrix = ray_matrix(start, end, distances, 0.5)
    np.testing.assert_allclose(matrix @ np.ones(matrix.shape[1]), distances)


def test_spatial_qc_rejects_a_cycle_and_keeps_one_run():
    lon = np.linspace(0, 0.03, 15)
    i, j = np.triu_indices(len(lon), 1)
    coords = dict(lon1=lon[i], lon2=lon[j], lat1=np.zeros(len(i)), lat2=np.zeros(len(i)))
    distances, _ = geodesic_km(**coords)
    freqs = np.array([2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2])
    c = np.full((len(i), len(freqs)), 1.5)
    reason = np.zeros_like(c, dtype=np.int32)
    pair = np.flatnonzero((i == 2) & (j == 12))[0]
    c[pair, 3] = distances[pair] / (distances[pair] / 1.5 + 1 / freqs[3])
    m = dict(c=c, reason=reason, snr=np.ones_like(c))
    reject_phase_outliers(m, coords, distances, freqs, min_points=3)
    assert reason[pair, 3] == REASONS["tomographic_residual"]
    np.testing.assert_array_equal(reason[pair] == 0, [True, True, True, False, False, False, False])
    assert np.count_nonzero(reason) == 4
