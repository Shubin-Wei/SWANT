"""Joint inversion of Rayleigh-wave phase travel times for Vsv and 2-psi azimuthal anisotropy (Gc/L, Gs/L).

Follows DAzimSurfTomo (Liu et al. 2019, JGR 124, 11394-11413, eq. 6-21):

  t(psi) = t_iso + int (dc/c^2) ds,   dc = K_G (Gc/L cos 2psi + Gs/L sin 2psi)

where psi is the segment azimuth clockwise from north (x = colatitude, z = longitude), rays are traced on the current
isotropic phase-velocity map, and K_G is the layer depth kernel under Bc/A = Gc/L, Bs/A = Gs/L, H = 0 (or Bc = Gc,
Bs = Gs when ``azim_mode="equal"``).

Two models are found: first the isotropic Vs model, then Vsv, Gc/L and Gs/L together from that model, minimizing

  MSE_weighted + smoothing and damping of Vsv + smoothing and damping of (1 + Gc/L) + smoothing and damping of (1 + Gs/L)

with the same Regularization instance (reference value 1) for both Gc/L and Gs/L so the result is invariant to
coordinate rotation.  Strength A = 0.5 sqrt((Gc/L)^2 + (Gs/L)^2) is half the peak-to-peak variation, and fast
direction phi = 0.5 atan2(Gs, Gc) is measured clockwise from north in [0, 180) degrees.
"""

from dataclasses import dataclass, replace

import numpy as np
from scipy.sparse import bmat, csr_matrix

from ..resources import one_blas_thread
from . import dsurf_input, dsurf_kernels, dsurf_main, dsurf_system
from .dsurf_forward import SYNTHETIC_DICING, forward
from .least_squares import solve
from .model_regularization import Regularization, smoothing_scale

INNER = (slice(None, -1), slice(1, -1), slice(1, -1))  # the inverted nodes of a model [depth, y, x]


@dataclass
class Prediction:
    """Predicted travel times, isotropic travel times, Huber weights, row-weighted derivative matrices, and count of
    interior (column, period) pairs where K_G was skipped due to low-velocity channel decay."""

    times: np.ndarray
    iso_times: np.ndarray
    weights: np.ndarray
    matrices: list
    azim_skipped: int


def strength_and_fast_direction(gc, gs):
    """Anisotropy strength A (half peak-to-peak, dimensionless) and fast direction (degrees clockwise from north)."""
    amp = 0.5 * np.hypot(gc, gs)
    phi_deg = (0.5 * np.degrees(np.arctan2(gs, gc))) % 180.0
    return amp, phi_deg


def gc_gs_from_amp_phi(amp, phi_deg):
    """(Gc/L, Gs/L) from half peak-to-peak strength ``amp`` and fast direction ``phi_deg`` (clockwise from north)."""
    rad2 = 2.0 * np.radians(phi_deg)
    return 2.0 * amp * np.cos(rad2), 2.0 * amp * np.sin(rad2)


def fast_direction_diff(phi1_deg, phi2_deg):
    """Shortest angular difference between two fast directions (degrees in [0, 90])."""
    return np.abs(((np.asarray(phi1_deg) - np.asarray(phi2_deg) + 90.0) % 180.0) - 90.0)


def azimuth_bins(project, jacobian, n_bins=12):
    """Count distinct path-azimuth bins (in [0, 180) deg, clockwise from north) touching each interior node."""
    m = project.measurements
    rows = m.calsurfg_rows()
    kk, ss, rr = rows[:, 0] - 1, rows[:, 1], rows[:, 2]
    sx = m.scx[kk, ss]
    sz = m.scz[kk, ss]
    rx, rz, _ = m.receiver_arrays(kk, ss, rr)
    dn = sx - rx  # northward (-delta colatitude)
    de = (rz - sz) * np.sin(0.5 * (sx + rx))  # eastward (delta longitude * sin colatitude)
    az = np.degrees(np.arctan2(de, dn)) % 180.0
    bins = np.minimum((az * n_bins / 180.0).astype(np.int64), n_bins - 1)

    nparam = jacobian.shape[1]
    seen = np.zeros((n_bins, nparam), dtype=bool)
    row_idx = np.repeat(np.arange(jacobian.shape[0]), np.diff(jacobian.indptr))
    nz_mask = jacobian.data != 0
    seen[bins[row_idx[nz_mask]], jacobian.indices[nz_mask]] = True
    c = project.control
    return seen.sum(axis=0).reshape(c.nz - 1, c.ny - 2, c.nx - 2)


def relative_rms(times, observed):
    return float(np.sqrt(np.mean((times / observed - 1) ** 2)))


class AzimuthalInversion:
    """Simultaneous inversion of Rayleigh-wave phase travel times for Vsv, Gc/L and Gs/L."""

    def __init__(self, project, workers=1, vp_vs=0.0, azim_mode="ratio", say=print):
        c = project.control
        if c.wave != "rayleigh":
            raise ValueError("azimuthal anisotropy is supported for Rayleigh waves only")
        if len(c.periods_rg):
            raise ValueError("azimuthal anisotropy is supported for phase velocities only")
        if c.travel_times == "waves":
            raise ValueError("azimuthal anisotropy is supported for ray travel times, not waves")
        self.project = project
        self.workers = workers
        self.vp_vs = vp_vs
        self.azim_mode = azim_mode
        self.say = say
        self.observed = project.measurements.observed
        self.control = c
        self.start = project.vs
        self.shape = self.start[INNER].shape
        self.size = int(np.prod(self.shape))
        self.smooth_vsv = self.regularization(self.start[INNER].copy(), c.weight, c.damp)
        self.end = ""
        dsurf_main._set_threads(workers)

    def regularization(self, m0, weight, damping):
        nz, ny, nx = self.shape
        p = self.project
        return Regularization(nx, ny, nz, m0, weight, damping, depths=p.depths, h_scale=smoothing_scale(p))

    def smooth_g(self, weight, damping):
        return self.regularization(np.ones(self.shape), weight, damping)

    def forward(self, vsv, anisotropic=True, dicing=None):
        """Travel times and derivatives for ``vsv`` (and azimuthal kernels when ``anisotropic`` is True)."""
        from .dsurf_forward import GDX

        c = self.control
        kernels = dsurf_kernels.LazyKernels(
            self.project.depths,
            vsv,
            c.periods_rc,
            c.minthk,
            self.workers,
            vp_vs=self.vp_vs,
            wave="rayleigh",
            azim=self.azim_mode if anisotropic else False,
        )
        model = dsurf_input.Project(c, self.project.measurements, self.project.depths, vsv)
        return forward(
            model,
            dsurf_main.REAL_FORWARD,
            self.workers,
            kernels,
            derivatives=True,
            dicing=GDX if dicing is None else dicing,
        )

    def synthetic_times(self, vsv, gc=None, gs=None, waves=False):
        """Travel times in a true model on the finer grid of ``dsurf_main.synthetic_data``."""
        c = self.control
        if waves:
            if gc is not None or gs is not None:
                raise ValueError("wave travel times are supported for isotropic models only")
            phase = dsurf_kernels.phase_velocities(
                self.project.depths, vsv, c.periods_rc, c.minthk, self.workers, vp_vs=self.vp_vs, wave="rayleigh"
            )
            truth = dsurf_input.Project(
                replace(c, travel_times="waves"), self.project.measurements, self.project.depths, vsv
            )
            kernels = dsurf_kernels.Kernels(phase, None)
            return forward(truth, dsurf_main.REAL_FORWARD, self.workers, kernels, False, SYNTHETIC_DICING).times
        aniso = gc is not None or gs is not None
        if not aniso:
            phase = dsurf_kernels.phase_velocities(
                self.project.depths, vsv, c.periods_rc, c.minthk, self.workers, vp_vs=self.vp_vs, wave="rayleigh"
            )
            truth = dsurf_input.Project(c, self.project.measurements, self.project.depths, vsv)
            kernels = dsurf_kernels.Kernels(phase, None)
            return forward(truth, dsurf_main.REAL_FORWARD, self.workers, kernels, False, SYNTHETIC_DICING).times
        f = self.forward(vsv, anisotropic=True, dicing=SYNTHETIC_DICING)
        times = f.times.astype(np.float64)
        if gc is not None:
            times = times + f.jacobian_cos @ np.asarray(gc, float)[INNER].ravel()
        if gs is not None:
            times = times + f.jacobian_sin @ np.asarray(gs, float)[INNER].ravel()
        return times

    def predict(self, vsv, gc=None, gs=None):
        aniso = gc is not None
        self.say("  depth kernels and travel times")
        f = self.forward(vsv, anisotropic=aniso)
        if aniso and f.azim_skipped:
            self.say(
                "  NOTE: %d interior (column, period) pairs exceeded channel decay limit; K_G set to 0" % f.azim_skipped
            )
        iso_times = f.times.astype(np.float64)
        if aniso:
            times = (
                iso_times
                + f.jacobian_cos @ np.asarray(gc, float)[INNER].ravel()
                + f.jacobian_sin @ np.asarray(gs, float)[INNER].ravel()
            )
        else:
            times = iso_times
        scale = np.maximum(self.observed.astype(np.float64), 1e-6)
        relative = ((self.observed - times.astype(np.float32)) / scale).astype(np.float32)
        w = dsurf_system.huber_weights(relative, self.control.threshold, self.project.measurements.row_periods())[
            0
        ].astype(np.float64)
        mats = (f.jacobian, f.jacobian_cos, f.jacobian_sin) if aniso else (f.jacobian,)
        matrices = [
            csr_matrix((g.data * np.repeat(w / scale, np.diff(g.indptr)), g.indices, g.indptr), g.shape) for g in mats
        ]
        return Prediction(times, iso_times, w, matrices, f.azim_skipped)

    def mean_square(self, state, weights):
        return float(np.sum((weights * (self.observed - state.times) / self.observed) ** 2) / np.sum(weights**2))

    def objective(self, state, weights, vsv, gc=None, gs=None, smooth_g=None):
        out = self.mean_square(state, weights) + self.smooth_vsv.penalty(vsv[INNER])
        if gc is not None:
            out += smooth_g.penalty(1.0 + gc[INNER]) + smooth_g.penalty(1.0 + gs[INNER])
        return out

    def system(self, state, vsv, gc=None, gs=None, smooth_g=None):
        f = 1.0 / np.sqrt(np.sum(state.weights**2))
        data_row = [f * m for m in state.matrices]
        blocks = [data_row]
        rhs = [f * state.weights * (self.observed - state.times) / self.observed]
        aniso = gc is not None
        reg_items = [(self.smooth_vsv, vsv[INNER])]
        if aniso:
            reg_items.extend([(smooth_g, 1.0 + gc[INNER]), (smooth_g, 1.0 + gs[INNER])])
        ncols = len(reg_items)
        for idx, (r, m) in enumerate(reg_items):
            rows, cols, values, b = r.rows(m, 0)
            row_blocks = [None] * ncols
            row_blocks[idx] = csr_matrix((values.astype(float), (rows, cols)), (r.row_count(), self.size))
            blocks.append(row_blocks)
            rhs.append(b)
        return bmat(blocks, format="csr"), np.concatenate(rhs)

    def updated(self, vsv, gc, gs, update):
        c = self.control
        vsv2 = vsv.copy()
        vsv2[INNER] = np.clip(vsv[INNER] + update[0], c.minvel, c.maxvel)
        if gc is None:
            return vsv2, None, None
        gc2 = gc.copy()
        gs2 = gs.copy()
        gc2[INNER] = gc[INNER] + update[1]
        gs2[INNER] = gs[INNER] + update[2]
        return vsv2, gc2, gs2

    def step_factor(self, update, vsv, gc, gs):
        c = self.control
        factor = dsurf_main.limited(update[0], np.clip(vsv[INNER] + update[0], c.minvel, c.maxvel) != vsv[INNER])
        if gc is not None:
            dv_az = 0.5 * vsv[INNER] * np.hypot(update[1], update[2])
            factor = min(factor, dsurf_main.limited(dv_az, np.ones(self.shape, dtype=bool)))
        return factor

    @one_blas_thread
    def invert(self, vsv, gc=None, gs=None, smooth_g=None):
        """Run Gauss-Newton iterations from ``vsv`` (and optional ``gc``, ``gs`` with ``smooth_g``)."""
        c, say, n = self.control, self.say, self.size
        aniso = gc is not None
        state = self.predict(vsv, gc, gs)
        promised = gained = None
        it = 0
        for it in range(1, c.maxiter + 1):
            weights = state.weights
            matrix, rhs = self.system(state, vsv, gc, gs, smooth_g)
            say("  iteration %d: solving the linear system (LSMR)" % it)
            rows = np.repeat(np.arange(matrix.shape[0]), np.diff(matrix.indptr))
            solution = solve(rows, matrix.indices, matrix.data, *matrix.shape, rhs)
            if solution.istop in dsurf_main.LSMR_NOT_CONVERGED:
                say("  LSMR stopped before converging: %s" % dsurf_main.LSMR_NOT_CONVERGED[solution.istop])
            update = [q.reshape(self.shape) for q in np.split(solution.x, solution.x.size // n)]
            factor = self.step_factor(update, vsv, gc, gs)
            before = self.objective(state, weights, vsv, gc, gs, smooth_g)
            length, gained, promised = 1.0, None, None
            for _ in range(dsurf_main.MAX_SHORTER + 1):
                vsv2, gc2, gs2 = self.updated(vsv, gc, gs, [q * (factor * length) for q in update])
                change = (vsv2 - vsv)[INNER].ravel()
                if aniso:
                    change = np.r_[change, (gc2 - gc)[INNER].ravel(), (gs2 - gs)[INNER].ravel()]
                slope = -2.0 * float(rhs @ (matrix @ change.astype(float)))
                if slope >= 0:
                    length *= 0.5
                    continue
                if promised is None:
                    promised = -slope * (1.0 - length / 2.0) / before
                    if promised < dsurf_main.CONVERGED:
                        say("  converged: the next update would lower the objective by %.2g %%" % (100 * promised))
                        break
                try:
                    new = self.predict(vsv2, gc2, gs2)
                except dsurf_kernels.NoVelocity as exc:
                    say("  update x %.2g does not lower the objective: %s" % (length, exc))
                    length *= 0.5
                    continue
                after = self.objective(new, weights, vsv2, gc2, gs2, smooth_g)
                if after <= before + dsurf_main.SUFFICIENT_DECREASE * slope:
                    gained = 1.0 - after / before
                    break
                say("  update x %.2g does not lower the objective" % length)
                length, expected = dsurf_main.shorter(length, slope / length, after - before)
                if expected < dsurf_main.CONVERGED * before:
                    promised = expected / before
                    say("  converged: a shorter update would lower the objective by %.2g %%" % (100 * promised))
                    break
            if gained is None:
                self.end = dsurf_main.ending(it - 1, c.maxiter, promised, None)
                return vsv, gc, gs, state, it - 1
            vsv, gc, gs, state = vsv2, gc2, gs2, new
            rms = 100.0 * relative_rms(state.times, self.observed)
            say("  iteration %d: relative residual (rms) %.3g %%" % (it, rms))
            if gained < dsurf_main.CONVERGED:
                say("  converged: the update lowered the objective by %.2g %%" % (100 * gained))
                break
        self.end = dsurf_main.ending(it, c.maxiter, promised, gained)
        return vsv, gc, gs, state, it

    def isotropic(self):
        return self.invert(self.start)

    def release(self, vs_iso, weight, damping=None):
        damp = self.control.damp if damping is None else damping
        zeros = np.zeros_like(vs_iso)
        return self.invert(vs_iso, zeros, zeros.copy(), self.smooth_g(weight, damp))
