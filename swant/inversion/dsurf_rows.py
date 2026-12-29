"""Sensitivity-matrix rows of DSurfTomo's CalSurfG (fdm -> d time / d Vs).

Numba kernels mirroring the row assembly of DSurfTomo a651faf (MIT), CalSurfG.f90: vertices with |fdm| above a cutoff
are combined with the node depth kernels, products in double precision rounded to REAL, and entries above the same
cutoff kept.  The node kernels are SWANT's derivatives along the Brocher (2005) relation (dsurf_kernels), so
CalSurfG's chain coe_a dc/dVp + coe_rho dc/drho is already in them.  Columns are (k-1)*nvz*nvx + (jj-1)*nvx + kk
(0-based here), i.e. the interior nodes in depth, longitude, latitude order; nodes of the last depth and of the outer
frame are fixed.  Rows are returned as CSR.

The cutoff (SWANT) is FTOL times the largest |fdm| of the row.  CalSurfG takes 1e-4 for every row, but fdm = dt/dc has a
unit, s^2/km: it is about the grid spacing over c^2 where a ray crosses a cell, 0.05-0.25 on a 1 km grid and a hundred
times less on a 10 m grid.  On synthetic arrays 1e-4 left out 18 % of the sensitivity there (43 % for pairs within two
cells; medians), and less than 0.1 % at 1 km.  Relative to its largest value a row keeps the same entries when the lengths and periods, or the
velocities, are multiplied by any number.  1e-3 keeps about as many entries as CalSurfG's value does on a 1 km grid.
"""

import numpy as np
from numba import njit, prange
from scipy.sparse import csr_matrix

FTOL = 1e-3


def cutoffs(fdm):
    """The cutoff of every row (module text)."""
    return FTOL * np.maximum(fdm.max(axis=(1, 2)), -fdm.min(axis=(1, 2)))


@njit(cache=True)
def _vertices(fdm, ftol, vj, vk):
    """The vertices (jj, kk) of one ray with |fdm| > ftol, in column order (jj, then kk) -> their number."""
    n = 0
    for jj in range(1, fdm.shape[0] - 1):
        for kk in range(1, fdm.shape[1] - 1):
            if abs(fdm[jj, kk]) > ftol:
                vj[n], vk[n] = jj, kk
                n += 1
    return n


@njit(cache=True, parallel=True)
def _count(F, fdm, knum, sen_vs, ftol, nparam):
    nz = sen_vs.shape[3]
    counts = np.zeros(fdm.shape[0], dtype=np.int64)
    for r in prange(fdm.shape[0]):
        vj = np.empty(fdm.shape[1] * fdm.shape[2], np.int64)
        vk = np.empty_like(vj)
        nv = _vertices(fdm[r], ftol[r], vj, vk)
        n = 0
        for k in range(nz - 1):
            for v in range(nv):
                if abs(F(sen_vs[knum[r], vj[v], vk[v], k] * np.float64(fdm[r, vj[v], vk[v]]))) > ftol[r]:
                    n += 1
        counts[r] = n
    return counts


@njit(cache=True, parallel=True)
def _fill(F, fdm, knum, sen_vs, ftol, nparam, indptr, indices, data):
    """The entries of each row in increasing column order (depth, then vertex), only over the vertices the ray
    touches: the work grows with the rows' entries, not with rows x parameters as a dense row per ray."""
    nz = sen_vs.shape[3]
    nvz = fdm.shape[1] - 2
    nvx = fdm.shape[2] - 2
    for r in prange(fdm.shape[0]):
        vj = np.empty(fdm.shape[1] * fdm.shape[2], np.int64)
        vk = np.empty_like(vj)
        nv = _vertices(fdm[r], ftol[r], vj, vk)
        at = indptr[r]
        for k in range(nz - 1):
            for v in range(nv):
                value = F(sen_vs[knum[r], vj[v], vk[v], k] * np.float64(fdm[r, vj[v], vk[v]]))
                if abs(value) > ftol[r]:
                    indices[at] = k * nvz * nvx + (vj[v] - 1) * nvx + (vk[v] - 1)
                    data[at] = value
                    at += 1


def assemble(fdm, knum, sen_vs, real=np.float32, ftol=None):
    """CSR rows of all data.

    fdm (rows, nvz+2, nvx+2) REAL; knum (rows,) 0-based kernel period index; sen_vs (periods, ny, nx, nz) double
    node kernels (derivatives along the Brocher relation, dsurf_kernels); ftol (rows,) optional per-row cutoff
    (default: cutoffs(fdm)).
    """
    real = np.dtype(real).type
    nz = sen_vs.shape[3]
    nparam = (fdm.shape[1] - 2) * (fdm.shape[2] - 2) * (nz - 1)
    args = (
        np.ascontiguousarray(fdm, real),
        np.ascontiguousarray(knum, np.int64),
        np.ascontiguousarray(sen_vs, np.float64),
    )
    ftol = cutoffs(args[0]) if ftol is None else np.ascontiguousarray(ftol, real)
    counts = _count(real, *args, ftol, nparam)
    indptr = np.zeros(len(counts) + 1, dtype=np.int64)
    np.cumsum(counts, out=indptr[1:])
    indices = np.empty(indptr[-1], dtype=np.int32)
    data = np.empty(indptr[-1], dtype=real)
    _fill(real, *args, ftol, nparam, indptr, indices, data)
    return csr_matrix((data, indices, indptr), shape=(len(counts), nparam))
