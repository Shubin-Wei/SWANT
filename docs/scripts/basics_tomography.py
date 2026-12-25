"""A small 2-D tomography for the figures of docs/basics: travel times along straight paths, and their smooth inversion.

The relative slowness s is given at the nodes of a square grid; the relative travel-time residual of a path is the mean
of s along it.  The inversion minimises the squared residuals plus weight^2 times the squared differences of neighbours.
"""

import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve


class Tomography:
    def __init__(self, stations, half_width, nodes, shortest=0.0, weight=0.15):
        """stations [n, 2] (km); the grid covers -half_width to half_width; pairs shorter than shortest are left out."""
        i, j = np.triu_indices(len(stations), 1)
        self.distance = np.hypot(*(stations[j] - stations[i]).T)
        use = self.distance >= shortest
        self.distance, self.start, self.end = self.distance[use], stations[i[use]], stations[j[use]]
        self.axis = np.linspace(-half_width, half_width, nodes)
        self.x, self.y = np.meshgrid(self.axis, self.axis)  # [y, x]
        self.G = self._paths()
        self.stations = stations
        step = sparse.diags([-1.0, 1.0], [0, 1], shape=(nodes - 1, nodes))
        same = sparse.identity(nodes)
        # as in swant the weight is of the differences over a fixed length, so that the grid does not matter
        rough = sparse.vstack([sparse.kron(same, step), sparse.kron(step, same)])
        normal = self.G.T @ self.G / len(self.distance) + weight**2 / nodes**2 * rough.T @ rough
        self.factor = cho_factor(normal.toarray())
        self.seen = np.asarray(self.G.sum(axis=0)).reshape(self.x.shape) > 0

    def _paths(self, points=200):
        """Weights of the nodes in the mean along each path (bilinear between the nodes)."""
        n, spacing = len(self.axis), self.axis[1] - self.axis[0]
        along = (np.arange(points) + 0.5) / points
        at = (self.start[:, None] + along[None, :, None] * (self.end - self.start)[:, None] - self.axis[0]) / spacing
        low = np.clip(at.astype(int), 0, n - 2)
        part = at - low
        row = np.repeat(np.arange(len(at)), points)
        G = 0
        for dx in (0, 1):
            for dy in (0, 1):
                w = np.abs(1 - dx - part[..., 0]) * np.abs(1 - dy - part[..., 1]) / points
                column = (low[..., 1] + dy) * n + low[..., 0] + dx
                G = G + sparse.csr_matrix((w.ravel(), (row, column.ravel())), shape=(len(at), n * n))
        return G

    def residuals(self, slowness):
        return self.G @ slowness.ravel()

    def invert(self, residuals):
        return cho_solve(self.factor, self.G.T @ residuals / len(residuals)).reshape(self.x.shape)


def checkerboard(x, y, size, amplitude):
    return amplitude * np.sin(np.pi * x / size) * np.sin(np.pi * y / size)
