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


def test_spatial_qc_ignores_pairs_without_measurements():
    lon = np.linspace(0, 0.03, 12)
    i, j = np.triu_indices(len(lon), 1)
    coords = dict(lon1=lon[i], lon2=lon[j], lat1=np.zeros(len(i)), lat2=np.zeros(len(i)))
    distance, _ = geodesic_km(**coords)
    freqs = np.array([20.0])
    rng = np.random.default_rng(42)
    c = 1.5 + 0.005 * rng.normal(size=(len(i), 1))
    c[8] = 1.2
    reason = np.zeros_like(c, dtype=np.int32)
    reject_phase_outliers(dict(c=c, reason=reason, snr=np.ones_like(c)), coords, distance, freqs, 1)

    # Additional tightly spaced stations with no accepted phase measurement.
    extra = np.arange(24) * 0.00001 + 0.04
    more = dict(lon1=extra, lon2=extra + 0.000005, lat1=np.zeros(len(extra)), lat2=np.zeros(len(extra)))
    all_coords = {k: np.r_[v, more[k]] for k, v in coords.items()}
    all_distance, _ = geodesic_km(**all_coords)
    all_c = np.vstack([c, np.full((len(extra), 1), np.nan)])
    all_reason = np.vstack([np.zeros_like(reason), np.full((len(extra), 1), REASONS["no_data"], np.int32)])
    reject_phase_outliers(dict(c=all_c, reason=all_reason, snr=np.ones_like(all_c)), all_coords, all_distance, freqs, 1)
    assert np.count_nonzero(reason) > 0
    np.testing.assert_array_equal(all_reason[: len(i)], reason)
