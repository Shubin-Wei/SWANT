"""The depths the Vsh / Vsv of swant joint comes from, and the share of it that comes back.

At its final model the joint inversion solves the rows [G; P] dm = [d; p] (JointInversion.system): G the weighted
travel-time derivatives of both waves, P the smoothing and damping.  A true change m of the parameters is therefore
recovered as R m with R = (G'G + P'P)^-1 G'G (Backus & Gilbert 1968; Aster et al. 2013; resolution.py), the
least-squares solution of [G; P] x = [G m; 0].  Solved for gamma = Vsh / Vsv changed by 1 in one whole depth layer
after the other, this gives for every node the horizontal sum of its averaging kernel at each depth:

  their sum          the share of a gamma equal at all depths that comes back (1: all of it, 0: gamma stays 1)
  centre, thickness  of the depths the value comes from (resolution.depth_centre_and_thickness)

They belong to the smoothing and damping used and to the paths and periods of the data, whose errors are not in them.
"""

import numpy as np

from .joint import INNER
from .least_squares import solve
from .resolution import depth_centre_and_thickness


def gamma_kernels(matrix, data_rows, nz):
    """matrix: the rows of JointInversion.system with gamma free, the first data_rows of them G -> the kernels [n, nz]
    of the n nodes [depth, y, x], summed over each depth."""
    n = matrix.shape[1] // 2
    rows = np.repeat(np.arange(matrix.shape[0]), np.diff(matrix.indptr))
    out = np.empty((n, nz))
    for k, layer in enumerate(np.split(np.arange(n, 2 * n), nz)):
        rhs = np.zeros(matrix.shape[0])
        rhs[:data_rows] = matrix[:data_rows][:, layer].sum(axis=1).A1
        out[:, k] = solve(rows, matrix.indices, matrix.data, *matrix.shape, rhs).x[n:]
    return out


def of_model(inversion, state, vsv, gamma, smooth_gamma):
    """Per inverted node [n, 3] of the final model of JointInversion.release: the share of gamma, and centre and
    thickness (km) of the depths it comes from; NaN where the share is 0."""
    matrix, _ = inversion.system(state, vsv, gamma, smooth_gamma)
    depths = inversion.projects[0].depths.astype(float)
    kernels = gamma_kernels(matrix, sum(len(o) for o in inversion.observed), len(vsv[INNER]))
    cells = np.diff(np.r_[0.0, 0.5 * (depths[:-1] + depths[1:])])
    out = np.full((len(kernels), 3), np.nan)
    out[:, 0] = kernels.sum(axis=1)
    for i in np.flatnonzero(out[:, 0]):
        out[i, 1:] = depth_centre_and_thickness(kernels[i], cells, depths[:-1])
    return out
