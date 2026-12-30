"""The least-squares solve of each 3-D iteration (SWANT 2.0.1, in place of DSurfTomo's single-precision LSMR call).

LSMR (Fong & Saunders 2011, SIAM J. Sci. Comput. 33, 2950-2971; scipy.sparse.linalg.lsmr) in double precision on
the column-scaled matrix A D, D = diag(1 / ||a_j||), x = D y:

- double precision: DSurfTomo runs LSMR in REAL with atol = btol = 1e-6.  Its stopping tests compare quantities
  down to about 1e-6 relative while REAL resolves about 1e-7, so they are seldom met: on SWANT's areal synthetic
  example four of six iterations ended at the iteration limit (400).  A Krylov solve stopped by its iteration
  count is itself a regularization (Hansen 1998, Rank-Deficient and Discrete Ill-Posed Problems, ch. 6), whose
  strength depends on the size of the problem, on top of the explicit one (model_regularization), so that the
  smoothing weight no longer meant the same on every data set.
- column scaling: the travel-time columns (s per km/s) and the smoothing rows differ by orders of magnitude between
  shallow and deep nodes; scaling every column to unit length is the simple preconditioning that LSQR's authors
  advise (Paige & Saunders 1982, ACM TOMS 8, 43-71) and does not change the least-squares solution, only how fast
  the iterations reach it.
- tolerances of the authors (atol = btol = 1e-6, conlim = 1e8) and their iteration limit, min(m, n); no damping.
"""

from dataclasses import dataclass

import numpy as np
from numba import njit, prange
from scipy.sparse.linalg import LinearOperator, lsmr

ATOL = BTOL = 1e-6
CONLIM = 1e8


@njit(cache=True, parallel=True)
def _times(row_start, cols, values, d, x, y):
    """y = (A D) x, applying column scaling on the fly without copying values to float64."""
    for r in prange(row_start.size - 1):
        acc = 0.0
        for k in range(row_start[r], row_start[r + 1]):
            c = cols[k]
            acc += (np.float64(values[k]) * d[c]) * x[c]
        y[r] = acc


@njit(cache=True)
def _times_transpose_csr(row_start, cols, values, d, y, x):
    """x = (A D)' y directly from CSR in strictly increasing row order (same column sum order as stable by_col)."""
    for i in range(x.size):
        x[i] = 0.0
    for r in range(row_start.size - 1):
        yr = y[r]
        if yr != 0.0:
            for k in range(row_start[r], row_start[r + 1]):
                c = cols[k]
                x[c] += (np.float64(values[k]) * d[c]) * yr


@njit(cache=True, parallel=True)
def _times_csr_reg(indptr, cols, values, scale, r_start, r_cols, r_values, d, held, x, y):
    """y = (A D) x for stacked [scale * G_csr; R_coo] skipping held columns."""
    m_data = indptr.size - 1
    for r in prange(m_data):
        acc = 0.0
        for k in range(indptr[r], indptr[r + 1]):
            c = cols[k]
            if not held[c]:
                acc += (np.float64(values[k] * scale) * d[c]) * x[c]
        y[r] = acc
    for r in prange(r_start.size - 1):
        acc = 0.0
        for k in range(r_start[r], r_start[r + 1]):
            c = r_cols[k]
            if not held[c]:
                acc += (np.float64(r_values[k]) * d[c]) * x[c]
        y[m_data + r] = acc


@njit(cache=True)
def _times_transpose_csr_reg(indptr, cols, values, scale, r_start, r_cols, r_values, d, held, y, x):
    """x = (A D)' y for stacked [scale * G_csr; R_coo] skipping held columns, in exact row order."""
    m_data = indptr.size - 1
    for i in range(x.size):
        x[i] = 0.0
    for r in range(m_data):
        yr = y[r]
        if yr != 0.0:
            for k in range(indptr[r], indptr[r + 1]):
                c = cols[k]
                if not held[c]:
                    x[c] += (np.float64(values[k] * scale) * d[c]) * yr
    for r in range(r_start.size - 1):
        yr = y[m_data + r]
        if yr != 0.0:
            for k in range(r_start[r], r_start[r + 1]):
                c = r_cols[k]
                if not held[c]:
                    x[c] += (np.float64(r_values[k]) * d[c]) * yr


@njit(cache=True)
def _col_norm_sq_csr_reg(cols, values, scale, r_cols, r_values, held, norm_sq):
    """Accumulate squared column norms of [scale * G_csr; R_coo], skipping held columns."""
    for k in range(values.size):
        c = cols[k]
        if not held[c]:
            v = np.float64(values[k] * scale)
            norm_sq[c] += v * v
    for k in range(r_values.size):
        c = r_cols[k]
        if not held[c]:
            v = np.float64(r_values[k])
            norm_sq[c] += v * v


@dataclass
class Solution:
    x: np.ndarray  # float64, n
    istop: int  # scipy/Fong & Saunders codes: 1, 2 converged, 3 condition limit, 7 iteration limit
    itn: int


def solve(rows, cols, values, m, n, b, atol=ATOL, btol=BTOL, conlim=CONLIM, maxiter=None):
    """min ||A x - b|| for the m x n matrix of nonzeros (rows, cols, values) (any order)."""
    rows = np.asarray(rows, np.int64)
    cols = np.asarray(cols, np.int64)
    values = np.asarray(values)
    norm = np.sqrt(np.bincount(cols, weights=np.asarray(values, np.float64) ** 2, minlength=n))
    d = np.where(norm > 0, 1.0 / np.where(norm > 0, norm, 1.0), 1.0)
    if rows.size and np.any(rows[1:] < rows[:-1]):
        order = np.argsort(rows, kind="stable")
        r_rows, r_cols, r_vals = rows[order], cols[order], values[order]
    else:  # already grouped by row (dsurf_main: data rows, then the smoothing rows)
        r_rows, r_cols, r_vals = rows, cols, values
    row_start = np.searchsorted(r_rows, np.arange(m + 1)).astype(np.int64)

    def matvec(x):
        y = np.empty(m)
        _times(row_start, r_cols, r_vals, d, np.ascontiguousarray(x, np.float64).ravel(), y)
        return y

    def rmatvec(y):
        x = np.empty(n)
        _times_transpose_csr(row_start, r_cols, r_vals, d, np.ascontiguousarray(y, np.float64).ravel(), x)
        return x

    op = LinearOperator((m, n), matvec=matvec, rmatvec=rmatvec, dtype=np.float64)
    y, istop, itn = lsmr(op, np.asarray(b, np.float64), atol=atol, btol=btol, conlim=conlim, maxiter=maxiter)[:3]
    return Solution(y * d, int(istop), int(itn))


def solve_csr(
    indptr,
    cols,
    values,
    scale,
    r_rows,
    r_cols,
    r_values,
    m_data,
    m_reg,
    n,
    b,
    held=None,
    atol=ATOL,
    btol=BTOL,
    conlim=CONLIM,
    maxiter=None,
):
    """min ||A x - b|| for A = [scale * G_csr; R_coo] with held columns zeroed out, without copying G."""
    indptr = np.ascontiguousarray(indptr, np.int64)
    cols = np.ascontiguousarray(cols, np.int32)
    values = np.ascontiguousarray(values)
    r_rows = np.asarray(r_rows, np.int64)
    r_cols = np.ascontiguousarray(r_cols, np.int64)
    r_values = np.ascontiguousarray(r_values)
    if r_rows.size and np.any(r_rows[1:] < r_rows[:-1]):
        order = np.argsort(r_rows, kind="stable")
        r_rows, r_cols, r_values = r_rows[order], r_cols[order], r_values[order]
    r_start = np.searchsorted(r_rows - m_data, np.arange(m_reg + 1)).astype(np.int64)
    held_mask = np.zeros(n, np.bool_) if held is None else np.ascontiguousarray(held, np.bool_)
    norm_sq = np.zeros(n, np.float64)
    _col_norm_sq_csr_reg(cols, values, scale, r_cols, r_values, held_mask, norm_sq)
    norm = np.sqrt(norm_sq)
    d = np.where(norm > 0, 1.0 / np.where(norm > 0, norm, 1.0), 1.0)
    m = m_data + m_reg

    def matvec(x):
        y = np.empty(m)
        _times_csr_reg(
            indptr,
            cols,
            values,
            scale,
            r_start,
            r_cols,
            r_values,
            d,
            held_mask,
            np.ascontiguousarray(x, np.float64).ravel(),
            y,
        )
        return y

    def rmatvec(y):
        x = np.empty(n)
        _times_transpose_csr_reg(
            indptr,
            cols,
            values,
            scale,
            r_start,
            r_cols,
            r_values,
            d,
            held_mask,
            np.ascontiguousarray(y, np.float64).ravel(),
            x,
        )
        return x

    op = LinearOperator((m, n), matvec=matvec, rmatvec=rmatvec, dtype=np.float64)
    y, istop, itn = lsmr(op, np.asarray(b, np.float64), atol=atol, btol=btol, conlim=conlim, maxiter=maxiter)[:3]
    return Solution(y * d, int(istop), int(itn))
