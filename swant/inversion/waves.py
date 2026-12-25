"""Phase travel times of waves, and their derivatives, on phase-velocity maps (inv.travel_times: waves).

A ray sees the velocities on a line; a wave of wavelength lambda sees a band around it, about sqrt(lambda x distance)
wide, and passes a body smaller than lambda with much less delay than the ray through it.  Here the time between two
stations is the phase of the wave itself.  At one frequency a surface wave on a map c obeys (Wielandt 1993; Tape et
al. 2007; Peter et al. 2007: membrane waves)

    laplacian G + (w / c)^2 G = -delta(source)                                                         (1)

G_AB, the field at B of a source at A, is what the correlation of A and B converges to.  Its travel time t is defined
as swant.dispersion measures it, from the phase of the outgoing wave of a uniform map:

    arg i H0(w t) = arg G_AB.                                                                             (2)

The phase leaves the number of cycles open.  In an inversion it is that which brings t next to the observed time, as
only the rest can be told from the data; elsewhere that nearest the first arrival of the rays.  The first model has to be
within half a cycle of the truth for this: dsurf_main begins with the times of rays and goes on from their model.

A change of the map changes G by the waves it scatters, of the first order (reciprocity: G_xB = G_Bx)

    d ln G_AB / dc(x) = -2 w^2 / c(x)^3  G_A(x) G_B(x) / G_AB                                           (3)

whose imaginary part, divided by w and the derivative of arg H0, is dt / dc.  In a uniform map and far from the
stations this is the phase kernel of Zhou, Dahlen & Nolet (2004, eq. 6.3).  G_A and G_B are the fields in the present
map, those that give (2): (3) is the exact derivative of the computed times, for strong anomalies too, and bending,
diffraction and multiple scattering are in both.

The phase is measured on a filtered packet, about a period long, not at one frequency: a wave scattered at x comes
T_A(x) + T_B(x) - T_AB later than the first arrival (T: times of the rays) and no longer meets it.  The derivatives
carry the envelope of that filter, exp(-(w delay)^2 / (4 alpha)) (ftan: exp(-alpha ((f - f0) / f0)^2) in frequency);
Zhou et al. (2004, sect. 3.3) do the same with the taper of theirs.  The times (2) are left at one frequency.

Numerics.  (1) on a square grid of POINTS nodes per median wavelength (LEAST per shortest) with the compact
fourth-order 9-point operator (Dx + Dy + h^2/6 Dx Dy) + M k^2, M = 1 + h^2/12 (Dx + Dy), D the second differences: at
10 nodes per wavelength its phase velocity is 0.03 % off (theta^4 / 480, theta = 2 pi / nodes per wavelength).  Outside
the map the edge velocities go on, and a perfectly matched layer (Berenger 1994; Chen et al. 2013) absorbs the waves.
The matrix is factorized once per map; every station is one solution.  The grid lies in the stereographic projection
around the centre of the map; it is conformal, so that (1) keeps its form on the sphere with k multiplied by the local
scale 1 / (1 + rho^2 / 4 R^2).
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit, prange
from scipy.sparse import csr_matrix, diags, identity, kron
from scipy.sparse.linalg import splu
from scipy.special import hankel1

from .. import resources
from ..ftan import alpha_for_freqs
from .dsurf_source import source_fields, srtimes

POINTS, LEAST = 10, 6
LAYER = 1.0  # thickness of the absorbing layer, wavelengths
REFLECTION = 1e-4  # of a wave that enters the layer upright


def stereographic(colat, lon, centre, radius):
    """Points (rad) on the plane that touches the sphere at centre (colatitude, longitude) -> x (south), y (east), km."""
    c0, l0 = centre
    cos = np.cos(colat) * np.cos(c0) + np.sin(colat) * np.sin(c0) * np.cos(lon - l0)
    k = 2 * radius / (1 + cos)
    x = -k * (np.cos(colat) * np.sin(c0) - np.sin(colat) * np.cos(c0) * np.cos(lon - l0))
    return x, k * np.sin(colat) * np.sin(lon - l0)


def from_stereographic(x, y, centre, radius):
    """The inverse of stereographic -> (colatitude, longitude)."""
    c0, l0 = centre
    rho = np.maximum(np.hypot(x, y), 1e-12)
    d = 2 * np.arctan(rho / (2 * radius))
    colat = np.arccos(np.clip(np.cos(d) * np.cos(c0) - x * np.sin(d) * np.sin(c0) / rho, -1, 1))
    return colat, l0 + np.arctan2(y * np.sin(d), rho * np.sin(c0) * np.cos(d) + x * np.cos(c0) * np.sin(d))


def cubic_spline(u):
    return np.array([(1 - u) ** 3, 4 - 6 * u**2 + 3 * u**3, 1 + 3 * u + 3 * u**2 - 3 * u**3, u**3]) / 6


def cubic_lagrange(u):
    """Weights of the nodes -1, 0, 1, 2 for a point at u in [0, 1]."""
    a, b, c = u + 1, u - 1, u - 2
    return np.array([-u * b * c / 6, a * b * c / 2, -a * u * c / 2, a * u * b / 6])


def interpolation(a, b, shape, weights):
    """Sparse [points, nodes of shape] of weights (cubic_spline, cubic_lagrange) at the node coordinates a, b."""
    i, j = (np.clip(np.floor(v).astype(np.int64), 1, n - 3) for v, n in ((a, shape[0]), (b, shape[1])))
    wa, wb = weights(a - i), weights(b - j)
    k, l = (v.ravel() for v in np.meshgrid(np.arange(4), np.arange(4), indexing="ij"))
    columns = (i + k[:, None] - 1) * shape[1] + j + l[:, None] - 1
    rows = np.broadcast_to(np.arange(a.size), columns.shape)
    return csr_matrix(((wa[k] * wb[l]).ravel(), (rows.ravel(), columns.ravel())), shape=(a.size, shape[0] * shape[1]))


def dissection(nx, ny, leaf=8):
    """Elimination order of the nodes of a grid that keeps its factors sparse (nested dissection; George 1973)."""
    order = []

    def cut(block):
        if min(block.shape) == 0:
            return
        if max(block.shape) <= leaf:
            order.append(block.ravel())
            return
        if block.shape[0] < block.shape[1]:
            block = block.T
        middle = block.shape[0] // 2
        cut(block[:middle])
        cut(block[middle + 1 :])
        order.append(block[middle])

    cut(np.arange(nx * ny).reshape(nx, ny))
    return np.concatenate(order)


def second_difference(n, h, k, layer):
    """d2/dx2 on n nodes, 1/s d/dx (1/s d/dx) with s = 1 + i sigma / k in the `layer` nodes at both ends -> (matrix, s)."""
    strength = 1.5 * np.log(1 / REFLECTION) / (layer * h)

    def s(i):
        depth = np.maximum(np.maximum(layer - i, i - (n - 1 - layer)), 0) / layer
        return 1 + 1j * strength / k * depth**2

    here, half = s(np.arange(n)), 1 / s(np.arange(n + 1) - 0.5)
    c = 1 / (here * h * h)
    return diags([(c * half[:-1])[1:], -c * (half[:-1] + half[1:]), (c * half[1:])[:-1]], [-1, 0, 1]), here


class Membrane:
    """Equation (1) on one phase-velocity map given by its B-spline coefficients [nvz + 2, nvx + 2] (dsurf_forward)."""

    def __init__(self, coefficients, period, gox, goz, dvx, dvz, radius):
        nz, nx = coefficients.shape
        self.w = 2 * np.pi / period
        self.centre, self.radius = (gox + (nx - 3) / 2 * dvx, goz + (nz - 3) / 2 * dvz), radius
        wavelength, self.h = spacing(coefficients, period)
        h = self.h
        layer = int(np.ceil(LAYER * wavelength / h))
        # the box around the map (its outline in the projection), and the layer
        a, b = np.linspace(0, nx - 3, 50), np.linspace(0, nz - 3, 50)
        edge = np.r_[np.c_[a, 0 * a], np.c_[a, 0 * a + b[-1]], np.c_[0 * b, b], np.c_[0 * b + a[-1], b]]
        x, y = stereographic(gox + edge[:, 0] * dvx, goz + edge[:, 1] * dvz, self.centre, radius)
        self.x0, self.y0 = x.min() - layer * h, y.min() - layer * h
        self.shape = tuple(int(np.ceil(np.ptp(v) / h)) + 1 + 2 * layer for v in (x, y))
        gx, gy = (v.ravel() for v in np.meshgrid(*(np.arange(n) * h for n in self.shape), indexing="ij"))
        gx, gy = gx + self.x0, gy + self.y0
        colat, lon = from_stereographic(gx, gy, self.centre, radius)
        # node coordinates in the spline: 1 at the first inner node; outside the map its edge
        v, u = np.clip((lon - goz) / dvz, 0, nz - 3) + 1, np.clip((colat - gox) / dvx, 0, nx - 3) + 1
        self.spline = interpolation(v, u, (nz, nx), cubic_spline)
        c = self.spline @ coefficients.ravel()
        k = self.w / c / (1 + (gx**2 + gy**2) / (4 * radius**2))
        (dx, sx), (dy, sy) = (second_difference(n, h, 2 * np.pi / wavelength, layer) for n in self.shape)
        dx, dy = kron(dx, identity(self.shape[1])), kron(identity(self.shape[0]), dy)
        self.mass = (identity(k.size) + h * h / 12 * (dx + dy)).tocsr()
        matrix = (dx + dy + h * h / 6 * (dx @ dy) + self.mass @ diags(k**2)).tocsc()
        self.order = dissection(*self.shape)
        self.factor = splu(
            matrix[self.order][:, self.order],
            permc_spec="NATURAL",
            diag_pivot_thresh=0.0,
            options={"SymmetricMode": True},
        )
        self.scattering = np.outer(sx, sy).ravel() * (-2 * k**2 / c) * h * h  # h^2 d(k^2)/dc

    def at(self, colat, lon):
        """Interpolation matrix from the grid to points (rad)."""
        x, y = stereographic(colat, lon, self.centre, self.radius)
        return interpolation((x - self.x0) / self.h, (y - self.y0) / self.h, self.shape, cubic_lagrange)

    def fields(self, points):
        """G of unit sources at the points (rows of `at`) -> [points, nodes]."""
        b = -(self.mass @ points.T).toarray() / self.h**2
        out = np.empty_like(b)
        out[self.order] = self.factor.solve(b[self.order])
        return out.T


def spacing(coefficients, period):
    """Median wavelength of the map and the node spacing of its grid, km."""
    speeds = coefficients[1:-1, 1:-1]
    wavelength = float(np.median(speeds)) * period
    return wavelength, min(wavelength / POINTS, float(speeds.min()) * period / LEAST)


def memory(coefficients, period, grid, radius, stations, a):
    """Bytes of travel_times, estimated: the factors (about 6 log2(n) complex numbers with an index per node), the
    fields of the stations with their right-hand sides, and the derivatives of the pairs with two arrays for their window."""
    wavelength, h = spacing(coefficients, period)
    nz, nx = coefficients.shape
    sides = np.array([nx * grid[2], nz * grid[3] * np.sin(grid[0] + nx / 2 * grid[2])]) * radius
    n = np.prod((sides + 2 * LAYER * wavelength) / h)
    return n * (6 * np.log2(n) * 24 + 4 * 16 * len(stations)) + 3 * 8 * len(a) * coefficients.size


def hankel_phase(x):
    """arg H0(x) and its derivative (Wronskian of J0 and Y0)."""
    h = hankel1(0, x)
    return np.angle(h), 2 / (np.pi * x * np.abs(h) ** 2)


@njit(cache=True, parallel=True)
def first_arrivals(velv, veln, stations, gox, goz, dvx, dvz, radius, dicing, sgdl, sgs):
    """Fast marching from every station [n, 2] (dsurf_source) -> (times at the inner spline nodes [n, nvz, nvx], times
    between the stations [n, n], status [n])."""
    n = len(stations)
    nodes = np.zeros((n, velv.shape[0] - 2, velv.shape[1] - 2))
    between = np.zeros((n, n))
    status = np.zeros(n, np.int64)
    dnx, dnz = dvx / dicing, dvz / dicing
    for s in prange(n):
        x, z = stations[s]
        f = source_fields(np.float64, x, z, velv, veln, gox, goz, dvx, dvz, radius, dicing, dicing, sgdl, sgs)
        status[s] = f[0]
        if status[s] == 0:
            nodes[s] = f[1][1::dicing, 1::dicing]
            for r in range(n):
                st, between[s, r] = srtimes(
                    np.float64, x, z, stations[r, 0], stations[r, 1], f[1], veln, gox, goz, dnx, dnz, radius
                )
                status[s] = max(status[s], st)
    return nodes, between, status


def travel_times(coefficients, period, grid, radius, stations, a, b, arrivals, near, derivatives=True):
    """Times (2) of the pairs of stations[n, 2] (colatitude, longitude in rad) a[m], b[m], and their derivatives (3)
    with respect to the spline coefficients -> (times [m], derivatives [m, nvz + 2, nvx + 2] or None).

    grid: gox, goz, dvx, dvz (rad); arrivals: (nodes, between) of first_arrivals; near [m]: the times next to which the
    cycles are taken (None: the first arrivals)."""
    m = Membrane(np.asarray(coefficients, np.float64), period, *grid, radius)
    points = m.at(*stations.T)
    g = m.fields(points)
    between = (points @ g.T).T[a, b]
    first = arrivals[1][a, b]
    x = m.w * (first if near is None else np.asarray(near, np.float64))
    phase = np.angle(between / 1j)  # G = i/4 H0(k r) on a uniform map
    for turn in range(4):  # the shift is at most half a cycle at first; Newton's steps are far below one after it
        theta, slope = hankel_phase(x)
        x = x + np.angle(np.exp(1j * (phase - theta))) / (1.0 if turn == 0 else slope)
    if not derivatives:
        return x / m.w, None
    per_phase = 1 / (hankel_phase(x)[1] * m.w)
    out = np.zeros((len(a), coefficients.size))
    spline = m.spline.tocsc()
    for v in range(coefficients.size):  # B-spline v: the nodes it covers, for all pairs of stations at once
        s = slice(spline.indptr[v], spline.indptr[v + 1])
        nodes = spline.indices[s]
        if nodes.size:
            field = g[:, nodes]
            scattered = (field * (m.scattering[nodes] * spline.data[s])) @ field.T
            out[:, v] = per_phase * (scattered[a, b] / between).imag
    delay = np.pad(arrivals[0], ((0, 0), (1, 1), (1, 1)), mode="edge")
    delay = (delay[a] + delay[b]).reshape(len(a), -1) - first[:, None]
    speed = float(np.median(coefficients))
    alpha = [alpha_for_freqs(t * speed, [1 / period], speed, isolated=True) for t in first]
    out *= np.exp(-((m.w * delay) ** 2) / (4 * np.array(alpha)))
    return x / m.w, out.reshape(-1, *coefficients.shape)


def phase_times(tasks, grid, radius, dicing, workers, derivatives=True):
    """travel_times of every task (spline coefficients, their fine grid (gridder), period, source[m, 2], receiver[m, 2],
    near), in order, as many at once as the cores and the memory allow."""
    if not tasks:
        return
    prepared = []
    for coefficients, fine, period, source, receiver, near in tasks:
        stations, index = np.unique(np.r_[source, receiver], axis=0, return_inverse=True)
        nodes, between, status = first_arrivals(coefficients, fine, stations, *grid, radius, *dicing)
        if status.any():
            raise ValueError("a station lies outside the model")
        a, b = index.reshape(2, -1)
        prepared.append((coefficients, period, grid, radius, stations, a, b, (nodes, between), near, derivatives))
    at_once = resources.parallel(len(tasks), workers, max(memory(*p[:6]) for p in prepared))
    with ThreadPoolExecutor(at_once) as pool:
        for first in range(0, len(prepared), at_once):
            yield from pool.map(lambda p: travel_times(*p), prepared[first : first + at_once])
