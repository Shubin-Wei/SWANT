"""Standard deviation of the final Vs about the true Vs averaged with the averaging kernels (swant resolution --errors).

The last iteration is linear: relative errors r of the travel times (weighted as in dsurf_main) change the model by
gain r, gain = H^-1 G' (resolution.solve).  An error of the calculation that is a change dv(x, T) of the velocity maps
goes the same way, because the entries of G at the depth nodes of a column are the derivative of the travel time with
respect to the velocity of the column times dv / dVs of the nodes (by_velocity).  No inversion is repeated.  Five errors, taken as
independent of each other:

random      The residuals after the inversion, grouped by station (the variance for data in pairs, robust to any
            correlation among the values of a station: Aronow, Samii & Assenova 2015): sum over stations of (sum of
            gain r of its data)^2 less the sum over pairs of the same; at least the latter.
Vp          Vp follows Vs with a scatter; in logs of 1673 boreholes its geometrical standard deviation is
            1.25 - 0.0663 Vs, to be used up to 3.5 km/s (Nagashima & Kawase 2021, eq. 5).  One such factor, the same at
            all depths and places, is applied to Vp.  The lower Vp is at least sqrt(2) Vs, a Poisson ratio of 0
            (as config.check_vp_vs): below it the scatter ends.  Of a normal distribution cut there, with Vp / Vs 1.5
            and a factor of 1.25, 0.65 of the standard deviation is left; half the difference of the two Vp is 0.63.
steps       Between two depth nodes Vs is taken as a straight line; it may be one step at an unknown depth between them.
            With that depth uniformly distributed the mean of the steps is the line itself, and each possible depth
            leaves a profile (step less line, less its projection onto the nodes) whose effect on the velocities is
            calculated; the variance is the mean of the squares.  (No earlier use of this was found.)
half-space  Its Vs is held at that of the starting model.  Its error is taken to be the change of Vs over the last
            interval.
linear      The travel times of the starting model, less those the derivatives in the final model predict for it: what
            the linear averaging leaves out over the whole change of the model.

Not in it: errors common to the velocities of all pairs, as from directional noise, a wrong reference or attenuation.
"""

from dataclasses import replace

import numpy as np
from numba import njit, prange
from scipy.sparse import csr_matrix

from . import dsurf_disp96 as D
from . import dsurf_kernels, dsurf_main
from .dsurf_forward import forward

F4 = np.float32
PARTS = ("random", "vp", "steps", "half_space", "linear")


@njit(cache=True, parallel=True)
def _vp_change(depths, vs, minthk, t, igr, vp_vs):
    """Half the difference of the velocities [periods, columns] of Rayleigh waves for Vp one standard deviation above and
    below (module text)."""
    out = np.zeros((t.size, vs.shape[1]))
    for i in prange(vs.shape[1]):
        v = vs[:, i].copy()
        vp, rho = D.materials(v, vp_vs)
        factor = (1.25 - 0.0663 * np.minimum(v, 3.5)).astype(F4)
        lower = np.maximum(vp / factor, F4(np.sqrt(2.0)) * v)  # module text
        for sign, p in ((0.5, vp * factor), (-0.5, lower)):
            n, h, a, b, r = D.refine(minthk, depths, p, v, rho)
            velocity = np.zeros(t.size)
            D.surfdisp96(h, a, b, r, n, t, velocity, igr, D._DC_FINE)
            if not np.all(velocity > 0):  # a root stepped over (dsurf_disp96)
                D.surfdisp96(h, a, b, r, n, t, velocity, igr, D._DC_FINER)
            out[:, i] += sign * velocity
    return out


def _fine_nodes(depths):
    """Depths with the intervals cut into equal cells -> (them, cells per interval): as many as surfdisp96 has layers for,
    at most 4."""
    cells = min(4, 99 // (len(depths) - 1))
    return np.interp(np.arange((len(depths) - 1) * cells + 1) / cells, np.arange(len(depths)), depths), cells


def step_profiles(depths):
    """[intervals, cells, fine nodes]: a unit step in one cell of one interval, less the straight line over the
    interval, less the least-squares projection of this onto the inverted nodes; and the values at the fine nodes of a
    unit value at each node [fine nodes, nodes]."""
    fine, cells = _fine_nodes(depths)
    hat = np.array([np.interp(fine, depths, e) for e in np.eye(len(depths))]).T
    h = np.diff(fine)
    product = np.diag(np.r_[h, 0] + np.r_[0, h]) / 3 + np.diag(h, 1) / 6 + np.diag(h, -1) / 6  # integral of e_i e_j
    onto = np.linalg.solve(hat.T @ product @ hat, hat.T @ product)
    out = np.zeros((len(depths) - 1, cells, len(fine)))
    for k in range(len(depths) - 1):
        for c in range(cells):
            at = np.arange(cells + 1)
            out[k, c, k * cells + at] = (at > c) - at / cells
            out[k, c] -= hat[:, :-1] @ (onto @ out[k, c])[:-1]
    return out, hat


def velocity_changes(depths, vs, control, workers, vp_vs):
    """{part: maps [changes, periods, columns]} for the columns vs [nodes with the half-space, columns]; the squares of
    what the changes of one part do to the model are added."""
    t, phase = np.asarray(control.periods_all, float), len(control.periods_rc)
    out = {"vp": np.zeros((1, len(t), vs.shape[1]))}
    if control.wave == "rayleigh":
        for igr, part in ((0, slice(0, phase)), (1, slice(phase, None))):
            if len(t[part]):
                out["vp"][0, part] = _vp_change(
                    depths.astype(F4), vs.astype(F4), F4(control.minthk), t[part], igr, vp_vs
                )
    profiles, hat = step_profiles(depths)
    fine = _fine_nodes(depths)[0]
    kernels = dsurf_kernels.depth_kernels(
        fine, (hat @ vs)[:, None, :], t, 1, workers, False, phase, vp_vs, control.wave
    ).vs[:, 0]  # [periods, columns, fine nodes]
    jumps = np.diff(vs, axis=0)
    steps = np.einsum("txz,kcz,kx->kctx", kernels, profiles, jumps, optimize=True) / np.sqrt(profiles.shape[1])
    out["steps"] = steps.reshape(-1, *steps.shape[2:])
    out["half_space"] = (kernels @ hat[:, -1] * jumps[-1])[None]
    return out


def random_variance(effects, stations):
    """effects [k, m]: gain times residual of every datum; stations [m, 2]: numbers of its two stations."""
    m = np.arange(len(stations))
    pair = np.unique(np.sort(stations, axis=1), axis=0, return_inverse=True)[1].ravel()
    of_pair = csr_matrix((np.ones(m.size), (m, pair)))
    of_station = csr_matrix((np.ones(2 * m.size), (np.r_[m, m], stations.T.ravel())))
    pairs, station = (np.sum((effects @ g) ** 2, axis=1) for g in (of_pair, of_station))
    return np.maximum(station - pairs, pairs)


def row_stations(measurements):
    """The numbers of the two stations of every datum [m, 2]."""
    ends = np.zeros((len(measurements.observed), 4))
    for (k, s, _), (lat, lon, row) in measurements.receivers.items():
        ends[int(row)] = measurements.scx[k, s], measurements.scz[k, s], lat, lon
    points = np.round(ends.reshape(-1, 2), 9)
    return np.unique(points, axis=0, return_inverse=True)[1].reshape(-1, 2)


def by_velocity(project, data, workers, vp_vs=0.0):
    """The rows of data, derivatives with respect to the inverted nodes, as derivatives with respect to the velocity maps
    -> (matrix [m, periods x columns], the horizontal numbers of these columns: those with derivatives).  An entry is
    this derivative times dv / dVs of its node: the least-squares fit over the entries of a column.  (Not the sum over the
    nodes over that of dv / dVs: that of a group velocity can be near zero, and small entries are missing.)"""
    c = project.control
    period = project.measurements.row_periods() - 1
    vs = project.vs[:, 1:-1, 1:-1]
    rows = np.repeat(np.arange(data.shape[0]), np.diff(data.indptr))
    depth, node = np.divmod(data.indices, vs[0].size)
    columns, at = np.unique(node, return_inverse=True)
    kernels = dsurf_kernels.depth_kernels(
        project.depths, vs.reshape(len(vs), -1)[:, None, columns], c.periods_all, c.minthk, workers, False,
        len(c.periods_rc), vp_vs, c.wave,
    ).vs[:, 0, :, :-1]  # fmt: skip
    kernel = kernels[period[rows], at, depth]
    index = rows, period[rows] * len(columns) + at
    shape = data.shape[0], len(c.periods_all) * len(columns)
    maps, square = (csr_matrix((x * kernel, index), shape) for x in (data.data, kernel))
    maps.data /= square.data
    return maps, columns


def deviations(system, gain, workers, vp_vs=0.0):
    """system: resolution.final_system; gain [k, m] of k nodes (resolution.solve) -> standard deviations (km/s) [k, 5] in
    the order of PARTS."""
    project, m0, data, _, (times, weight) = system
    c, m = project.control, project.measurements
    observed = m.observed.astype(float)
    scale = weight / np.sqrt(np.sum(weight.astype(float) ** 2)) / observed
    maps, columns = by_velocity(project, data, workers, vp_vs)
    effect = (maps.T @ gain.T).T  # change of the model per change of the velocity maps
    vs = project.vs[:, 1:-1, 1:-1].reshape(len(project.depths), -1)[:, columns].astype(float)
    out = {"random": random_variance(gain * (scale * (observed - times)), row_stations(m))}
    for part, changes in velocity_changes(np.asarray(project.depths, float), vs, c, workers, vp_vs).items():
        out[part] = np.sum((effect @ changes.reshape(len(changes), -1).T) ** 2, axis=1)

    start = project.vs.copy()
    inner = (slice(None, -1), slice(1, -1), slice(1, -1))
    final = start[inner].ravel().astype(float)
    start[inner] = m0.reshape(start[inner].shape)
    phase = dsurf_kernels.phase_velocities(
        project.depths, start, c.periods_all, c.minthk, workers, len(c.periods_rc), vp_vs, c.wave
    )
    model = replace(project, vs=start)
    first = forward(model, dsurf_main.REAL_FORWARD, workers, dsurf_kernels.Kernels(phase, None), False).times
    out["linear"] = (gain @ (scale * (first - times) - data @ (m0 - final))) ** 2
    return np.sqrt(np.array([out[p] for p in PARTS])).T
