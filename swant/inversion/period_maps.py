"""Phase and group velocity maps of single periods (swant maps), from the travel times of swant disp.

Surface-wave tomography (Barmin et al. 2001; Lin et al. 2008) without a depth inversion: for every period and kind of
velocity the map v that minimizes

    (1/W2) ||W (t_obs - t(v)) / t_obs||^2 + (w^2/n) ||D (v - v0) / v0||^2 + (d^2/n) ||(v - v0) / v0||^2

v0, the reference and the starting value, is the median velocity of the pairs at that period.  This is the inversion of
swant inv for a model of one layer whose velocity is that of the map (map_kernels), and it is computed by the same
code: rays traced in the present map, or waves (inv.travel_times; dsurf_main), Huber weights, first differences D scaled to a third of the median
wavelength, here that of the period (model_regularization).  The periods, the pairs they need and the grid follow the
rules of swant inv, so that the maps can be compared with its model node by node.

A map is a cubic B-spline whose coefficients are the unknowns; the values written are those of the spline at the nodes.

Resolution: the rows of R = (G'G + P)^-1 G'G (Barmin et al. 2001, eq. 34), each summed up by two standard deviations of
the Gaussian that fits it (Levshin et al. 2005; Lin et al. 2008), as swant resolution does for the 3-D model.

Results in OUTPUT/5_maps/data (the figures in its figures/), velocity: phase or group:
  maps.csv      velocity, period, lon, lat, v (km/s), dv (% of the reference v0), horizontal resolution and distance
                of the centre of its kernel from the node (km; under the array only), DWS (sum of the derivatives of
                the data; 0: no data), sigma_kms (random data error in km/s, excluding smoothing bias)
  fit.csv       per velocity and period: travel times, reference v0, rms residual of v0 and of the map, variance
                reduction, relative rms residual, median horizontal resolution and median wavelength (km)
  stations.csv  lon, lat of the stations used
"""

import io
import os
import shutil
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse import csr_matrix, diags, kron
from threadpoolctl import threadpool_limits

from .. import geo, resources
from ..disp_pairs import sides_differ_at
from ..step import Step, need
from ..steps import STEPS
from . import dsurf_input, dsurf_main, model_errors
from . import project as P
from .dsurf_kernels import Kernels
from .resolution import final_system, horizontal_centre, horizontal_resolution
from .run import grid_spacing, inversion_curve, measurements, residual_table

FOLDER = STEPS["maps"].folder
DEPTHS = np.array([0.0, 1.0])  # the inverted layer and the fixed half-space, which no ray sees
WIDEST = 10.0  # the velocities stay between v0 / WIDEST and v0 x WIDEST, only to keep them positive


def map_kernels(depths, vs):
    """The kernels of a model whose first layer is the map itself: v = model, dv / dmodel = 1."""
    partials = np.zeros((1, *vs.shape[1:], 2))
    partials[..., 0] = 1.0
    return Kernels(vs[:1].astype(np.float64), partials)


def invert(pdir, records, kind, period, v0, grid, inv, weight, wave, workers, cfg=None):
    """Invert the travel times of one period for its map -> number of updates; the project stays in pdir."""
    os.makedirs(pdir)
    code = P.KINDS[kind][1]
    rows = [dict(r, index={(code, 1): r["on_map"][kind, period]}) for r in records if (kind, period) in r["on_map"]]
    info = P.write_surfdata(rows, os.path.join(pdir, "surfdata.dat"), wave)
    settings = dict(inv, weight=weight, vs_min=v0 / WIDEST, vs_max=v0 * WIDEST)
    P.write_control(
        os.path.join(pdir, "DSurfTomo.in"), grid, len(DEPTHS), info["nsrc"], settings, {kind: [period]}, wave=wave
    )
    P.write_model(os.path.join(pdir, "MOD"), DEPTHS, np.full(len(DEPTHS), v0), grid)
    if cfg:
        P.write_topography(pdir, cfg, grid, {kind: [period]})
    return dsurf_main.run(
        pdir,
        workers=workers,
        kernels=map_kernels,
        screen=io.StringIO(),
        dws_file="dws.txt",
        write_iterations=False,
    )


def spline_values(ny, nx):
    """Sparse matrix from the B-spline coefficients at the inner nodes to the values there (weights 1/6, 2/3, 1/6)."""
    lon, lat = (diags([1 / 6, 2 / 3, 1 / 6], [-1, 0, 1], shape=(n, n)) for n in (ny, nx))
    return kron(lon, lat, format="csr")


def velocities(pdir):
    """The map of a finished inversion -> (lon, lat, v0, values at the nodes, DWS), nodes by longitude, then latitude."""
    c = dsurf_input.read_control(os.path.join(pdir, "DSurfTomo.in"))
    v0 = float(dsurf_input.read_model(os.path.join(pdir, "MOD"), c.nx, c.ny, c.nz)[1][0, 0, 0])
    coefficients = np.loadtxt(os.path.join(pdir, "DSurfTomo.inMeasure.dat"), ndmin=2)[:, 3]
    lon = float(c.gozd) + np.arange(c.ny - 2) * float(c.dvzd)
    lat = float(c.goxd) - np.arange(c.nx - 2) * float(c.dvxd)
    v = v0 + spline_values(c.ny - 2, c.nx - 2) @ (coefficients - v0)  # the outer boundary is fixed at v0
    dws = np.loadtxt(os.path.join(pdir, "dws.txt"), ndmin=2)[:, 3]
    return np.repeat(lon, lat.size), np.tile(lat, lon.size), v0, v, dws


def resolution_matrix(pdir, workers, nodes=None):
    """R of the values at the nodes with respect to the coefficients of the true map, at the final map.
    With nodes, also return random standard deviations at those nodes (km/s), NaN elsewhere.
    The residuals are propagated through the same final linear system and spline as the map itself.
    Smoothing bias is excluded.
    """
    project, _, data, prior, (times, weight) = final_system(pdir, workers, kernels=map_kernels)
    normal = (data.T.astype(np.float64) @ data).toarray()
    prior = prior.astype(np.float64)
    spline = spline_values(project.control.ny - 2, project.control.nx - 2)
    with threadpool_limits(workers, "blas"):
        factor = cho_factor(normal + (prior.T @ prior).toarray())
        resolution = spline @ cho_solve(factor, normal)
        if nodes is None:
            return resolution
        observed = project.measurements.observed.astype(float)
        residual = weight / np.linalg.norm(weight.astype(float)) * (observed - times) / observed
        stations = model_errors.row_stations(project.measurements)
        sigma = np.full(spline.shape[0], np.nan)
        sigma[nodes] = np.sqrt(clustered_variance(factor, data, spline[nodes], residual, stations))
    return resolution, sigma


def clustered_variance(factor, data, spline, residual, stations):
    """The station-clustered variance of the spline values, as in model_errors.random_variance.

    Summing the weighted data rows in each cluster before solving gives the same effects by linearity:
    S H^-1 (sum_i G_i' r_i). Solve for blocks of clusters to bound the dense workspace.
    """
    m = np.arange(len(stations))
    pair = np.unique(np.sort(stations, axis=1), axis=0, return_inverse=True)[1].ravel()
    of_pair = csr_matrix((np.ones(m.size), (pair, m)))
    of_station = csr_matrix((np.ones(2 * m.size), (stations.T.ravel(), np.r_[m, m])))
    weighted = data.multiply(residual[:, None]).tocsr()

    def squares(groups):
        rhs = (groups @ weighted).tocsr()
        variance = np.zeros(spline.shape[0])
        for first in range(0, rhs.shape[0], 512):
            block = rhs[first : first + 512].toarray().T
            effects = spline @ cho_solve(factor, block, overwrite_b=True, check_finite=False)
            variance += np.einsum("ij,ij->i", effects, effects)
        return variance

    pairs, station = (squares(groups) for groups in (of_pair, of_station))
    return np.maximum(station - pairs, pairs)


def resolutions(matrix, xy, nodes, spacing, workers):
    """horizontal_resolution and the distance of horizontal_centre from the node, for the rows `nodes` of matrix ->
    [node, 2], NaN at the other nodes."""

    def one(i):
        across = horizontal_resolution(matrix[i], np.hypot(*(xy - xy[i]).T), spacing)
        return across, np.hypot(*(horizontal_centre(matrix[i], xy) - xy[i]))

    out = np.full((len(xy), 2), np.nan)
    with ThreadPoolExecutor(workers) as pool:
        out[nodes] = list(pool.map(one, nodes))
    return out


def under_array(lon, lat, stations, line, spacing):
    """Indices of the nodes in the convex hull of the stations [n, 2]; a line: within a node spacing of a station."""
    from ..plotting import maps

    if not line:
        return np.flatnonzero(maps.inside_polygon(lon, lat, maps.hull_ring(*stations.T)))
    kx, ky = P.KM_PER_DEG * np.cos(np.radians(lat.mean())), P.KM_PER_DEG
    d = np.hypot((lon[:, None] - stations[:, 0]) * kx, (lat[:, None] - stations[:, 1]) * ky).min(axis=1)
    return np.flatnonzero(d <= spacing)


def run(cfg, weight=None):
    """weight: the smoothing weight in the place of inv.weight."""
    from .. import config as C
    from ..plotting import maps

    if weight is not None:
        cfg = {**cfg, "inv": {**cfg["inv"], "weight": weight}}
    C.check_inv(cfg)
    disp = need(cfg, "3_disp", "dispersion.csv")
    line = cfg["data"]["array"] == "line"
    with Step(cfg, FOLDER, ["data", "inv", "cores"]) as step:
        inv = cfg["inv"]
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        tab, least = measurements(step, inv, disp)
        stations = np.unique(np.r_[np.c_[tab["lon1"], tab["lat1"]], np.c_[tab["lon2"], tab["lat2"]]], axis=0)
        if not line:
            maps.hull_ring(*stations.T)  # stations on a line have none: say so before the inversions
        curves = {kind: inversion_curve(tab, kind, least) for kind in P.KINDS}
        curves = {kind: a for kind, a in curves.items() if len(a)}
        if sum(len(curve) for curve in curves.values()) > P.MAX_PERIODS:
            raise RuntimeError("more than %d periods; narrow inv.band_hz" % P.MAX_PERIODS)
        if not curves:
            raise RuntimeError("no period of %s has %d pairs" % (disp, least))
        if "phase" in curves:
            sides_differ_at(os.path.join(os.path.dirname(disp), "measurements.h5"), curves["phase"][:, 0], step.say)
        spacing = grid_spacing(step, inv, tab, next(iter(curves)))
        grid = P.grid([(lat, lon) for lon, lat in stations], spacing)
        step.say("grid: %d x %d nodes (latitude x longitude) every %.3g km" % (grid["nx"], grid["ny"], spacing))
        step.say("smoothing weight %g, damping %g (as inv.weight, inv.damping)" % (inv["weight"], inv["damping"]))
        tables, fits = [], []
        for kind, curve in curves.items():
            records = P.records(tab, kind, {kind: {round(float(t), 6) for t in curve[:, 0]}})[0]
            for period, v0, _ in curve:
                table, fit = one_map(step, records, kind, round(float(period), 6), v0, grid, stations, line, n_cores)
                tables.append(table)
                fits.append(fit)
        write(step, tables, fits, stations)
        step.draw()


def one_map(step, records, kind, period, v0, grid, stations, line, workers):
    """Invert one period -> its rows of maps.csv and fit.csv."""
    pdir, inv, wave = step.path("work"), step.cfg["inv"], step.cfg["data"]["wave"]
    clear(pdir)
    updates = invert(pdir, records, kind, period, v0, grid, inv, inv["weight"], wave, workers, step.cfg)
    lon, lat, v0, v, dws = velocities(pdir)
    spacing = grid["dvxd"] * P.KM_PER_DEG
    nodes = under_array(lon, lat, stations, line, spacing)
    xy = np.c_[geo.local_xy_km(lon, lat)]
    matrix, sigma = resolution_matrix(pdir, workers, nodes[dws[nodes] > 0])
    resolution = resolutions(matrix, xy, nodes, spacing, workers)
    n, _, start, final, reduction, relative = residual_table(pdir)[0][0][2:8]
    clear(pdir)
    width = float(np.nanmedian(resolution[:, 0]))
    step.say(
        "  %s velocity, %.4g s (%.4g Hz): %d travel times, reference %.3f km/s, residual rms %.3g -> %.3g s (%.2f %%), "
        "resolution %.3g km (median), wavelength %.3g km; %s"
        % (kind, period, 1 / period, n, v0, start, final, relative, width, v0 * period, updates[-1]["end"])
    )
    table = np.c_[np.full(v.size, period), lon, lat, v, 100 * (v / v0 - 1), resolution, dws, sigma]
    return (kind, table), (kind, period, n, v0, start, final, reduction, relative, width, v0 * period)


def write(step, tables, fits, stations):
    with open(step.path("maps.csv"), "w") as fh:
        fh.write("velocity,period_s,lon,lat,v_kms,dv_percent,resolution_km,centre_offset_km,dws,sigma_kms\n")
        for kind, table in tables:
            for row in table:
                fh.write("%s,%.6f,%.6f,%.6f,%.5f,%.3f,%.4g,%.4g,%.6g,%.6g\n" % (kind, *row))
    with open(step.path("fit.csv"), "w") as fh:
        fh.write(
            "velocity,period_s,travel_times,v_reference_kms,rms_start_s,rms_final_s,var_reduction_pct,"
            "rms_rel_final_pct,resolution_km,wavelength_km\n"
        )
        for row in fits:
            fh.write("%s,%.6f,%d,%.5f,%.6f,%.6f,%.1f,%.2f,%.4g,%.4g\n" % row)
    np.savetxt(step.path("stations.csv"), stations, fmt="%.6f", delimiter=",", header="lon,lat", comments="")
    step.number("maps", {kind: sum(k == kind for k, _ in tables) for kind in dict(tables)})


def clear(pdir):
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
