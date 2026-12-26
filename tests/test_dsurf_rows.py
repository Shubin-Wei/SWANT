"""Row assembly of the DSurfTomo-compatible sensitivity matrix."""

import numpy as np
import pytest

pytest.importorskip("numba")
from swant.inversion import dsurf_rows as rows  # noqa: E402


def test_cutoffs_order_and_double_products():
    nz, ny, nx = 3, 4, 5
    nvz, nvx = ny - 2, nx - 2
    fdm = np.zeros((2, nvz + 2, nvx + 2), np.float32)
    fdm[0, 1, 2] = -0.5
    fdm[0, 2, 1] = 4e-4  # below the cutoff, 5e-4: the vertex is skipped
    fdm[0, 0, 1] = -0.4  # outer frame vertex: never a parameter
    fdm[1, 2, 3] = 2e-4
    sen_vs = np.full((1, ny, nx, nz), 0.3)
    sen_vs[..., 1] = 9e-4  # second depth: |row| below the cutoff after assembly
    g = rows.assemble(fdm, np.array([0, 0]), sen_vs)
    value = np.float32(0.3 * np.float64(np.float32(-0.5)))
    column = (1 - 1) * nvx + (2 - 1)  # jj = 1, kk = 2
    assert g.dtype == np.float32 and g.shape == (2, (nz - 1) * nvz * nvx)
    assert g[0].indices.tolist() == [column] and g[0, column] == value
    assert g[1].indices.tolist() == [nvx + (3 - 1)]


def test_a_row_keeps_the_same_entries_at_any_scale():
    rng = np.random.default_rng(1)
    fdm = -(10.0 ** rng.uniform(-5, -1, (4, 7, 8))) * rng.integers(0, 2, (4, 7, 8))
    fdm[3] = 0  # no ray
    sen_vs = 10.0 ** rng.uniform(-4, 0, (2, 7, 8, 4))
    period = np.array([0, 1, 1, 0])
    at_1_km = rows.assemble(fdm, period, sen_vs, np.float64)
    at_8_m = rows.assemble(fdm / 128, period, sen_vs, np.float64)  # lengths and periods divided by 128
    assert 0 < at_1_km.nnz < 3 * np.count_nonzero(fdm[:, 1:-1, 1:-1])
    assert np.array_equal(at_8_m.indptr, at_1_km.indptr) and np.array_equal(at_8_m.indices, at_1_km.indices)
    assert np.array_equal(at_8_m.data * 128, at_1_km.data)
