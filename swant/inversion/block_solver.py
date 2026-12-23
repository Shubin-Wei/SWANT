"""Cholesky solution of a sparse symmetric system on a 3-D grid whose nodes are tied to adjacent grid rows only.

Taken one grid row after the other the matrix is block tridiagonal: dense diagonal blocks D, sparse blocks E between
neighbouring rows.  Block elimination (Golub & Van Loan 2013, sect. 4.5) then needs dense triangular solutions only,
which BLAS does for many right-hand sides at once:
    S_1 = D_1,  S_k = D_k - E_k S_(k-1)^-1 E_k'
    forward   z_k = b_k - E_k S_(k-1)^-1 z_(k-1)
    backward  x_k = S_k^-1 (z_k - E_(k+1)' x_(k+1))
"""

import numpy as np
from scipy.linalg import cho_factor, cho_solve


class GridCholesky:
    """Factors of matrix [n, n] (sparse, positive definite) for parameters in the order of shape (depth, y, x)."""

    def __init__(self, matrix, shape):
        node = np.arange(matrix.shape[0]).reshape(shape)
        axis = 1 if shape[1] >= shape[2] else 2  # many small blocks rather than few large ones
        self.rows = np.moveaxis(node, axis, 0).reshape(shape[axis], -1)
        matrix = matrix.tocsr()
        self.factors, self.between = [], []
        for k, row in enumerate(self.rows):
            block = matrix[row][:, row].toarray()
            if k:
                e = matrix[row][:, self.rows[k - 1]]
                self.between.append(e)
                block -= e @ cho_solve(self.factors[-1], e.T.toarray(), check_finite=False)
            self.factors.append(cho_factor(block, lower=True, overwrite_a=True, check_finite=False))

    def solve(self, b):
        """b [n, k] -> x [n, k]."""
        x = np.empty(b.shape)
        last = None
        for k, row in enumerate(self.rows):
            z = b[row] if last is None else b[row] - self.between[k - 1] @ last
            last = x[row] = cho_solve(self.factors[k], z, check_finite=False)
        for k in range(len(self.rows) - 2, -1, -1):
            back = self.between[k].T @ x[self.rows[k + 1]]
            x[self.rows[k]] -= cho_solve(self.factors[k], back, check_finite=False)
        return x
