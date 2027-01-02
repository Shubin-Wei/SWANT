"""Spatial resolution of the final model (swant resolution), from the linear system of swant inv.

At the final model the inversion minimizes a quadratic function of the update with normal matrix H = G'G + P: G the
weighted travel-time derivatives and P the smoothing and damping (model_regularization), both as dsurf_main solves
them.  Row i of the resolution matrix R = H^-1 G'G is the averaging kernel of node i (Backus & Gilbert 1968; Aster et
al. 2013): the estimate there is the starting model plus the true perturbation averaged with it, plus the effect of the
errors of the data.

With m data and W = P^-1 G' both follow exactly from S = I + G W, the size of the data (Tarantola 2005):
    R = W S^-1 G     trace R = m - trace S^-1, the number of parameters the data resolve.
P is sparse and factorized once (block_solver); it has an inverse only with damping (inv.damping > 0).  Kernels are
computed at nodes under the array, thinned horizontally to at most --nodes of them.

Four numbers sum up a kernel, taken for the relative perturbation dVs / Vs0:
  horizontal resolution   two standard deviations of the Gaussian that fits the kernel summed over depth (Levshin et
                          al. 2005), at least the grid spacing;
  centre offset           the horizontal distance from the node to the centre (Backus & Gilbert 1970) of that same
                          kernel, the distortion of Fichtner & Trampert (2011): the Gaussian is centred at the node, so
                          where the offset is not small against the resolution, the value comes from beside the node;
  depth centre, thickness  the centre and the spread of Backus & Gilbert (1970) of the kernel summed over each depth:
                          a centre off the depth of the node means that its value comes from another depth.

The errors of the data are not in these numbers.  A standard deviation from H^-1 is left out on purpose: it takes the
errors of the travel times for independent and unbiased, which those of the periods of one pair are not.  With --errors
model_errors gives one that does not.

Results in OUTPUT/5_resolution/data (the figures in its figures/):
  resolution.csv   lon, lat, depth, Vs, horizontal resolution, centre offset, depth centre and thickness (km), sum of
                   the kernel (1: a uniform perturbation is recovered in full; 0: the starting model); with --errors
                   sd_percent, the standard deviation of Vs, and its parts (model_errors)
  depth_kernels.csv  a row per node depth: what each depth layer contributes to the value there, the kernel summed
                   horizontally (medians over the nodes; negative: the layer enters with the opposite sign)
  centre_kernels.h5  the kernels of every depth at the node nearest the centre of the array [node depth, depth, lon, lat],
                     integrals over the layers layer_km thick
"""

import os
from dataclasses import replace

import h5py
import numpy as np
from numba import njit, prange
from scipy.linalg import cho_solve, cholesky
from scipy.linalg.lapack import dtrtri
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from .. import resources
from ..step import Step, data_dir, need
from ..steps import STEPS
from . import dsurf_input, dsurf_main, model_errors
from . import project as P
from .block_solver import GridCholesky
from .model_regularization import Regularization, smoothing_scale
from .run import DIR as INV_DIR
from .run import PROJECT

FOLDER = STEPS["resolution"].folder
NODES = 500  # nodes evaluated at most, by default
COLUMNS = 1000  # right-hand sides of one sparse solution


@njit(cache=True, parallel=True)
def _product(indptr, indices, data, x):
    """Sparse row matrix times a block of vectors x [n, k]."""
    y = np.zeros((indptr.size - 1, x.shape[1]))
    for r in prange(indptr.size - 1):
        for p in range(indptr[r], indptr[r + 1]):
            value, column = data[p], indices[p]
            for k in range(x.shape[1]):  # an array expression here would allocate once per nonzero
                y[r, k] += value * x[column, k]
    return y


@njit(cache=True)
def _add_csr(matrix, indptr, indices, data):
    """Add sparse CSR matrix entries into dense matrix in-place."""
    for r in range(indptr.size - 1):
        for p in range(indptr[r], indptr[r + 1]):
            matrix[r, indices[p]] += data[p]


@njit(cache=True, parallel=True)
def _trace_prior_inv(indptr, indices, data, l_inv):
    """Exact || prior @ L^{-T} ||_F^2 = trace(H^{-1} prior^T prior) without forming an extra n x n matrix."""
    n = l_inv.shape[0]
    m = indptr.size - 1
    row_sums = np.zeros(m, np.float64)
    for r in prange(m):
        p0, p1 = indptr[r], indptr[r + 1]
        if p0 < p1:
            first = indices[p0]
            for p in range(p0 + 1, p1):
                if indices[p] < first:
                    first = indices[p]
            row_sum = 0.0
            for j in range(first, n):
                acc = 0.0
                for p in range(p0, p1):
                    c = indices[p]
                    if c <= j:
                        acc += data[p] * l_inv[j, c]
                row_sum += acc * acc
            row_sums[r] = row_sum
    return row_sums.sum()


def _solve_model_space(data, prior, nodes, used, workers=1, say=lambda text: None, need_gain=True):
    """Model-space Cholesky solution when n < m: exact R, trace(R) and optional gain without an m x m matrix."""
    n = data.shape[1]
    if 8 * n * n > 0.8 * (resources.available_memory() or np.inf):
        raise MemoryError("swant resolution: %d parameters need %.0f GB of memory" % (n, 8e-9 * n * n))
    prior = prior.astype(np.float64)
    normal = np.zeros((n, n), dtype=np.float64, order="F")
    chunk = 20000
    m = data.shape[0]
    for first in range(0, m, chunk):
        part = data[first : first + chunk].astype(np.float64)
        gram = (part.T @ part).tocsr()
        _add_csr(normal, gram.indptr, gram.indices, gram.data)
        say("  normal matrix: %d / %d" % (min(first + chunk, m), m))
    prior_t_prior = (prior.T @ prior).tocsr()
    _add_csr(normal, prior_t_prior.indptr, prior_t_prior.indices, prior_t_prior.data)
    with threadpool_limits(workers, "blas"):
        lower = cholesky(normal, lower=True, overwrite_a=True, check_finite=False)
        eye = np.zeros((n, len(nodes)), dtype=np.float64)
        eye[nodes, np.arange(len(nodes))] = 1.0
        z = cho_solve((lower, True), eye, check_finite=False)
        kernels = eye.T - (prior_t_prior @ z).T
        if need_gain:
            of_all = np.zeros((len(nodes), len(used)), dtype=np.float64)
            of_all[:, used] = (data.astype(np.float64) @ z).T
        else:
            of_all = None
        inverse, _ = dtrtri(lower, lower=1, overwrite_c=1)
    trace_p = _trace_prior_inv(prior.indptr, prior.indices, prior.data, inverse)
    return kernels, float(n) - float(trace_p), of_all


def solve(data, prior, nodes, shape, workers=1, say=lambda text: None, need_gain=True):
    """Data rows G and regularization rows (P = prior' prior), both csr, of the parameters [depth, y, x] of shape ->
    (rows i of R [k, n] for the parameters i = nodes, trace of R, the same rows of H^-1 G' [k, data] or None when
    need_gain is False)."""
    used = np.diff(data.indptr) > 0  # a row without derivatives resolves nothing
    data = data[used]
    m, n = data.shape
    if n < m:
        return _solve_model_space(data, prior, nodes, used, workers=workers, say=say, need_gain=need_gain)
    if 8 * m * m > 0.8 * (resources.available_memory() or np.inf):
        raise MemoryError("swant resolution: %d data need %.0f GB of memory" % (m, 8e-9 * m * m))
    prior = prior.astype(np.float64)
    system = np.empty((m, m), order="F")
    w = np.empty((len(nodes), m))  # the rows of W at the nodes
    with threadpool_limits(workers, "blas"):
        factor = GridCholesky(prior.T @ prior, shape)
        for first in range(0, m, COLUMNS):
            part = slice(first, first + COLUMNS)
            block = factor.solve(data[part].toarray().T.astype(np.float64))
            system[first:, part] = _product(data.indptr[first:], data.indices, data.data, block)  # the lower triangle
            w[:, part] = block[nodes]
            say("  data: %d / %d" % (min(first + COLUMNS, m), m))
        system[np.diag_indices(m)] += 1.0
        lower = cholesky(system, lower=True, overwrite_a=True, check_finite=False)
        gain = cho_solve((lower, True), w.T, check_finite=False)
        inverse, _ = dtrtri(lower, lower=1, overwrite_c=1)
    of_all = None
    if need_gain:
        of_all = np.zeros((len(nodes), len(used)))
        of_all[:, used] = gain.T
    return (data.T @ gain).T, m - float(np.sum(inverse**2)), of_all


def final_system(pdir, workers, vp_vs=0.0, kernels=None):
    """The system of the model swant inv delivered -> (project with that model, starting Vs of the parameters, data
    rows, regularization rows, (travel times, Huber weights)).  kernels: as in dsurf_main.run."""
    from functools import partial

    from . import dsurf_kernels

    start = dsurf_input.read_project(pdir)
    c = start.control
    vs = start.vs.copy()
    final = np.loadtxt(os.path.join(pdir, "DSurfTomo.inMeasure.dat"), ndmin=2)[:, 3]
    inner = (slice(None, -1), slice(1, -1), slice(1, -1))
    vs[inner] = final.reshape(vs[inner].shape)
    project = replace(start, vs=vs)
    kernels = kernels or partial(
        dsurf_kernels.LazyKernels,
        periods=c.periods_all,
        minthk=c.minthk,
        workers=workers,
        nrc=len(c.periods_rc),
        vp_vs=vp_vs,
        wave=c.wave,
    )
    times, weight, residual, indptr, cols, values = dsurf_main._predict(
        project, start.measurements.observed, workers, kernels, {}
    )
    m0 = start.vs[inner]
    reg = Regularization(
        c.nx - 2, c.ny - 2, c.nz - 1, m0, c.weight, c.damp, depths=start.depths, h_scale=smoothing_scale(start)
    )
    r_rows, r_cols, r_values, _ = reg.rows(vs[inner], 0)
    n = m0.size
    scale = np.sqrt(np.sum(weight.astype(np.float64) ** 2))  # as dsurf_main: the data term is a weighted mean
    data = csr_matrix((values / scale, cols, indptr), shape=(residual.size, n))
    prior = csr_matrix((r_values, (r_rows, r_cols)), shape=(reg.row_count(), n))
    return project, m0.ravel().astype(np.float64), data, prior, (times, weight)


@njit(cache=True, nogil=True)
def gaussian_misfit(kernel, distance, g):
    """Sum of the squares of kernel - a exp(-distance^2 / 2 g^2) with the best a."""
    square = product = norm = 0.0
    for k in range(kernel.size):
        shape = np.exp(-0.5 * (distance[k] / g) ** 2)
        square += kernel[k] ** 2
        product += shape * kernel[k]
        norm += shape**2
    return square - product**2 / norm


def horizontal_resolution(kernel, distance, spacing):
    """Two standard deviations of the Gaussian a exp(-r^2 / 2 g^2) that fits the kernel at distances r (km) from its
    node; at least the grid spacing.  NaN where the kernel has no positive value at the node."""
    from scipy.optimize import minimize_scalar

    if kernel[np.argmin(distance)] <= 0:
        return np.nan

    def misfit(log_g):
        return gaussian_misfit(kernel, distance, np.exp(log_g))

    # a coarse scan first: far from the width of the kernel the misfit is flat
    scan = np.linspace(np.log(0.25 * spacing), np.log(2 * distance.max()), 40)
    best = int(np.argmin([misfit(v) for v in scan]))
    limits = scan[max(best - 1, 0)], scan[min(best + 1, len(scan) - 1)]
    return max(spacing, 2 * float(np.exp(minimize_scalar(misfit, bounds=limits, method="bounded").x)))


def horizontal_centre(kernel, xy):
    """Centre [2] of the kernel [n] at the points xy [n, 2]: the point about which the spread of Backus & Gilbert
    (1970), integral |x - centre|^2 A^2, is smallest."""
    power = kernel**2
    return power @ xy / power.sum()


def depth_centre_and_thickness(kernel, thickness):
    """Centre and spread (Backus & Gilbert 1970) of the kernel [nz], whose values are integrals over cells of the
    given thickness, one below the other from the surface: 12 integral (z - centre)^2 A^2 dz / (integral A dz)^2, L for a
    boxcar of length L."""
    middle = np.cumsum(thickness) - thickness / 2  # not the depth of the node: that of the first is the surface
    power = kernel**2 / thickness  # A^2 dz
    centre = np.sum(middle * power) / power.sum()
    second = np.sum(((middle - centre) ** 2 + thickness**2 / 12) * power)  # within a cell A is constant
    return float(centre), float(12 * second / kernel.sum() ** 2)


def select_nodes(lon, lat, nz, stations, line, most):
    """Parameter indices of nodes under the array (a line: within half a node spacing of a station), at every depth:
    every s-th node in both directions and every s-th along the edge of the array (a line: and the last one), with the
    smallest s that leaves at most `most` -> (indices [k], s)."""
    from ..plotting import inv_figures

    inside = (
        inv_figures._inside(stations, lon, lat, 1, False)[:, :, 0] if not line else near_stations(lon, lat, stations)
    )
    j, i = np.nonzero(inside)
    n = np.arange(len(j))
    around = np.pad(inside, 1)
    edge = ~(around[:-2, 1:-1] & around[2:, 1:-1] & around[1:-1, :-2] & around[1:-1, 2:])[j, i]
    turn = np.full(len(j), -1)  # the place of a node on the way around the edge
    turn[edge] = np.argsort(np.argsort(np.arctan2(i[edge] - i.mean(), j[edge] - j.mean()), kind="stable"))
    for s in range(1, max(len(lon), len(lat), len(j)) + 1):
        if line:
            keep = (n % s == 0) | (n == len(n) - 1)
        else:
            keep = (j % s == s // 2) & (i % s == s // 2) | edge & (turn % s == 0)
        if 0 < keep.sum() * nz <= most:
            return (np.arange(nz)[:, None] * inside.size + j[keep] * len(lat) + i[keep]).ravel(), s
    raise ValueError("swant resolution --nodes %d: at least one node per depth is needed (%d depths)" % (most, nz))


def near_stations(lon, lat, stations):
    """Nodes [nlon, nlat] within half a node spacing of a station."""
    slon, slat = (np.array([s[k] for s in stations.values()]) for k in ("lon", "lat"))
    kx, ky = P.KM_PER_DEG * np.cos(np.radians(slat.mean())), P.KM_PER_DEG
    d = np.hypot((lon[:, None, None] - slon) * kx, (lat[None, :, None] - slat) * ky).min(axis=-1)
    return d <= 0.5 * abs(lat[1] - lat[0]) * ky


def nearest_column(nodes, xy, stations, ky, kx):
    """Horizontal index of the node, of those given, nearest the mean position of the stations."""
    middle = [np.mean([s[k] for s in stations.values()]) * f for k, f in (("lon", kx), ("lat", ky))]
    columns = np.unique(nodes % len(xy))
    return columns[np.argmin(np.hypot(*(xy[columns] - middle).T))]


def summarize(kernel, node, shape, xy, cells, spacing):
    """horizontal_resolution, the distance of horizontal_centre from the node, depth_centre_and_thickness and the sum
    of one kernel [n] of the relative perturbation."""
    k = kernel.reshape(shape[0], -1)
    at = node % k.shape[1]
    flat = k.sum(axis=0)
    across = horizontal_resolution(flat, np.hypot(*(xy - xy[at]).T), spacing)
    return (
        across,
        float(np.hypot(*(horizontal_centre(flat, xy) - xy[at]))),
        *depth_centre_and_thickness(k.sum(axis=1), cells),
        float(kernel.sum()),
    )


def run(cfg, nodes=NODES, errors=False):
    from .. import config as C
    from ..plotting import inv_figures

    C.check_inv(cfg)
    if float(cfg["inv"]["damping"]) == 0:
        raise C.ConfigError("swant resolution needs inv.damping > 0: without it the prior has no finite variance")
    src = data_dir(cfg, INV_DIR, PROJECT)
    need(cfg, INV_DIR, PROJECT, "DSurfTomo.inMeasure.dat")
    with Step(cfg, FOLDER, ["data", "inv", "cores"]) as step:
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        dsurf_main._set_threads(n_cores)
        step.say("depth kernels and travel times in the final model")
        system = final_system(src, n_cores, P.vp_vs(cfg))
        project, m0, data, prior, _ = system
        c = project.control
        nz, ny, nx = c.nz - 1, c.ny - 2, c.nx - 2
        lon = float(c.gozd) + np.arange(ny) * float(c.dvzd)
        lat = float(c.goxd) - np.arange(nx) * float(c.dvxd)
        stations = inv_figures.surfdata_stations(src)
        chosen, stride = select_nodes(lon, lat, nz, stations, cfg["data"]["array"] == "line", nodes)
        step.say(
            "%d of %d nodes: every depth, one in %d horizontally under the array and along its edge"
            % (len(chosen), m0.size, stride)
        )
        spacing = float(c.dvxd) * P.KM_PER_DEG
        ky, kx = P.KM_PER_DEG, P.KM_PER_DEG * np.cos(np.radians(lat.mean()))
        xy = np.c_[np.repeat(lon, nx) * kx, np.tile(lat, ny) * ky]
        depths = np.asarray(project.depths, float)
        edges = np.r_[0.0, 0.5 * (depths[:-1] + depths[1:])]
        kernels, resolved, gain = solve(data, prior, chosen, (nz, ny, nx), n_cores, step.say, need_gain=errors)
        step.number("parameters", m0.size)
        step.number("parameters resolved by the data (trace of R)", round(resolved, 1))
        centre = nearest_column(chosen, xy, stations, ky, kx)
        rows, layers, column = [], [], []
        for node, row in zip(chosen, kernels):
            relative = row * m0 / m0[node]
            layers.append(relative.reshape(nz, -1).sum(axis=1))
            if node % len(xy) == centre:
                column.append(relative.reshape(nz, ny, nx))
            shape = summarize(relative, node, (nz, ny, nx), xy, np.diff(edges), spacing)
            k, j, i = np.unravel_index(node, (nz, ny, nx))
            rows.append((lon[j], lat[i], depths[k], project.vs[k, j + 1, i + 1], *shape))
        table = np.array(rows)
        header = "lon,lat,depth_km,vs_kms,horizontal_resolution_km,centre_offset_km,depth_centre_km,depth_thickness_km,kernel_sum"
        columns = table
        if errors:
            step.say("errors of Vs")
            sd = 100 * model_errors.deviations(system, gain, n_cores, P.vp_vs(cfg)) / table[:, 3:4]
            sd = np.c_[np.sqrt(np.sum(sd**2, axis=1)), sd]
            columns = np.c_[table, sd]
            header += ",sd_percent," + ",".join("sd_%s_percent" % p for p in model_errors.PARTS)
            for z in np.unique(table[:, 2]):
                step.say(
                    "  depth %.3g km: standard deviation of Vs %.2g %% (random %.2g, Vp %.2g, steps %.2g, half-space %.2g,"
                    " linearization %.2g; medians)" % (z, *np.median(sd[table[:, 2] == z], axis=0))
                )
        formats = ["%.6f", "%.6f", "%.4f", "%.5f"] + ["%.4f"] * (columns.shape[1] - 4)
        np.savetxt(step.path("resolution.csv"), columns, formats, ",", header=header, comments="")
        layers = np.array([np.median(np.array(layers)[table[:, 2] == z], axis=0) for z in np.unique(table[:, 2])])
        np.savetxt(
            step.path("depth_kernels.csv"),
            np.c_[depths[:nz], layers],
            fmt="%.4f",
            delimiter=",",
            header=",".join(["depth_km"] + ["from_%g_km" % z for z in depths[:nz]]),
            comments="",
        )
        with h5py.File(step.path("centre_kernels.h5"), "w") as h:
            h["lon"], h["lat"], h["depth_km"], h["layer_km"] = lon, lat, depths[:nz], np.diff(edges)
            h["node_lon_lat"] = lon[centre // nx], lat[centre % nx]
            h.create_dataset("kernels", data=np.array(column, np.float32), compression="gzip")
        summary = by_depth(table)
        for row in summary:
            step.say(
                "  depth %.3g km: horizontal resolution %.3g km, kernel %.3g km beside the node, "
                "centred at %.3g km depth, %.3g km thick, sum %.2f (medians)" % tuple(row)
            )
        step.draw()


def by_depth(table):
    """Medians over the nodes of each depth: depth and the five numbers of the kernels."""
    out = []
    for z in np.unique(table[:, 2]):
        t = table[table[:, 2] == z]
        out.append((z, *np.nanmedian(t[:, 4:], axis=0)))
    return np.array(out)
