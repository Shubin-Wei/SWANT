"""Joint inversion of the phase travel times of Rayleigh and Love waves for Vsv and gamma = Vsh / Vsv.

In a layered medium with a vertical axis of symmetry Rayleigh waves depend on Vsv and not on Vsh, Love waves on both
(dsurf_disp96: their forward calculation takes gamma; Vp and density follow Vsv, eta = 1).  Two models are found:

  one Vs                 one isotropic Vs for both waves (gamma = 1)
  Vsv and Vsh / Vsv      from that model, both unknowns at every node; gamma of the half-space stays 1

as the radial anisotropy is usually released step by step (Moschetti et al. 2010).  Both minimize

  (s^2 / 2) (MSE_R / sigma_R^2 + MSE_L / sigma_L^2) + smoothing and damping of Vsv + the same of gamma,
  1 / s^2 = (1 / sigma_R^2 + 1 / sigma_L^2) / 2

MSE: the Huber-weighted mean square of the relative residuals of one wave, sigma: its relative residual when it is
inverted alone.  Dividing each wave by its own number of data keeps the larger data set from deciding the model (Julia
et al. 2000 with p = 0.5); with equal sigmas the data term is the mean of the two mean squares, so that the smoothing
weights mean the same as in swant inv.  Regularization: model_regularization, for Vsv as in swant inv, for gamma with 1 as
its starting model.  Every iteration is that of dsurf_main: rays (or waves, inv.travel_times of each wave, after the
first inversion with rays) of each wave in its own velocity maps, a Gauss-Newton update, limited to 0.5 km/s of either
velocity and shortened until it lowers the objective, with Vsv and Vsh within the bounds of swant inv.
"""

from dataclasses import dataclass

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
    """The travel times of one wave in a model, their Huber weights and the weighted derivatives of their logarithms
    with respect to Vsv and (when it is free) gamma; the columns without a Love mode at some period."""

    times: np.ndarray
    weights: np.ndarray
    matrices: list
    without_mode: int


def wave_shares(sigma):
    """The factors s^2 / (2 sigma^2) of the two mean squares (module text)."""
    sigma = np.asarray(sigma, float)
    return 0.5 / sigma**2 / np.mean(1 / sigma**2)


class JointInversion:
    """projects: the Rayleigh and the Love project (dsurf_input.Project) on one grid with one starting model."""

    def __init__(self, projects, sigma, workers=1, vp_vs=0.0, say=print):
        self.projects, self.workers, self.vp_vs, self.say = projects, workers, vp_vs, say
        self.observed = [p.measurements.observed for p in projects]
        self.shares = wave_shares(sigma)
        self.control = projects[0].control  # Vs smoothing, damping and bounds, iterations
        self.start = projects[0].vs
        self.shape = self.start[INNER].shape
        self.size = int(np.prod(self.shape))
        c = self.control
        self.smooth_vsv = self.regularization(self.start[INNER].copy(), c.weight, c.damp)
        dsurf_main._set_threads(workers)

    def regularization(self, m0, weight, damping):
        nz, ny, nx = self.shape
        p = self.projects[0]
        return Regularization(nx, ny, nz, m0, weight, damping, depths=p.depths, h_scale=smoothing_scale(p))

    def smooth_gamma(self, weight, damping):
        return self.regularization(np.ones(self.shape), weight, damping)

    def forward(self, project, vsv, gamma, observed=None):
        """Travel times and derivatives of one wave (gamma None: isotropic; observed: dsurf_forward.forward)."""
        c = project.control
        gamma = gamma if c.wave == "love" else None
        kernels = dsurf_kernels.LazyKernels(
            project.depths, vsv, c.periods_rc, c.minthk, self.workers, vp_vs=self.vp_vs, wave=c.wave, gamma=gamma
        )
        model = dsurf_input.Project(c, project.measurements, project.depths, vsv)
        return forward(model, dsurf_main.REAL_FORWARD, self.workers, kernels, observed=observed)

    def synthetic_times(self, vsv, gamma):
        """Travel times of both waves in a true model, on the finer grid of dsurf_main.synthetic_data."""
        out = []
        for p in self.projects:
            c = p.control
            phase = dsurf_kernels.phase_velocities(
                p.depths,
                vsv,
                c.periods_rc,
                c.minthk,
                self.workers,
                vp_vs=self.vp_vs,
                wave=c.wave,
                gamma=gamma if c.wave == "love" else None,
            )
            model = dsurf_input.Project(c, p.measurements, p.depths, vsv)
            kernels = dsurf_kernels.Kernels(phase, None)
            f = forward(model, dsurf_main.REAL_FORWARD, self.workers, kernels, False, SYNTHETIC_DICING)
            out.append(f.times)
        return out

    def predict(self, vsv, gamma=None):
        self.say("  depth kernels and travel times")
        out = []
        for p, observed in zip(self.projects, self.observed):
            f = self.forward(p, vsv, gamma, observed)
            times, scale = f.times.astype(np.float32), np.maximum(observed.astype(float), 1e-6)
            relative = ((observed - times) / scale).astype(np.float32)
            w = dsurf_system.huber_weights(relative, p.control.threshold, p.measurements.row_periods())[0].astype(float)
            matrices = [
                csr_matrix((g.data * np.repeat(w / scale, np.diff(g.indptr)), g.indices, g.indptr), g.shape)
                for g in (f.jacobian, f.jacobian_gamma)
                if g is not None
            ]
            out.append(Prediction(times.astype(float), w, matrices, f.without_mode))
        return out

    def mean_squares(self, state, weights):
        """Weighted mean square of the relative residuals of each wave."""
        pairs = zip(state, weights, self.observed)
        return np.array([np.sum((w * (o - s.times) / o) ** 2) / np.sum(w**2) for s, w, o in pairs])

    def objective(self, state, weights, vsv, gamma=None, smooth_gamma=None):
        """weights: held fixed over an iteration."""
        out = self.shares @ self.mean_squares(state, weights) + self.smooth_vsv.penalty(vsv[INNER])
        return out if gamma is None else out + smooth_gamma.penalty(gamma[INNER])

    def system(self, state, vsv, gamma=None, smooth_gamma=None):
        """The rows A dm = b of one iteration: the data of the two waves, the smoothing and damping of Vsv and, below
        them, of gamma; its columns follow those of Vsv."""
        blocks, rhs = [], []
        for s, o, share in zip(state, self.observed, self.shares):
            f = np.sqrt(share / np.sum(s.weights**2))
            blocks.append([f * m for m in s.matrices])
            rhs.append(f * s.weights * (o - s.times) / o)
        for r, m in ((self.smooth_vsv, vsv), (smooth_gamma, gamma))[: 1 if gamma is None else 2]:
            rows, cols, values, b = r.rows(m[INNER], 0)
            blocks.append([csr_matrix((values.astype(float), (rows, cols)), (r.row_count(), self.size))])
            rhs.append(b)
        if gamma is not None:
            blocks[0].append(None)  # Rayleigh waves do not depend on gamma
            blocks[2].append(None)
            blocks[3].insert(0, None)
        return bmat(blocks, format="csr"), np.concatenate(rhs)

    def updated(self, vsv, gamma, update):
        """The model after the update [of Vsv, of gamma]: Vsv and Vsh = gamma Vsv within the Vs bounds."""
        c = self.control
        vsv2, gamma2 = vsv.copy(), None
        vsv2[INNER] = np.clip(vsv[INNER] + update[0], c.minvel, c.maxvel)
        if gamma is not None:
            gamma2 = gamma.copy()
            gamma2[INNER] = np.clip(gamma[INNER] + update[1], c.minvel / vsv2[INNER], c.maxvel / vsv2[INNER])
        return vsv2, gamma2

    def step_factor(self, update, vsv, gamma):
        """dsurf_main.limited for the larger change of Vsv and Vsh: one factor for both unknowns."""
        c = self.control
        changes = [(vsv[INNER], update[0])]
        if gamma is not None:
            changes.append(((gamma * vsv)[INNER], gamma[INNER] * update[0] + vsv[INNER] * update[1]))
        return min(dsurf_main.limited(d, np.clip(v + d, c.minvel, c.maxvel) != v) for v, d in changes)

    @one_blas_thread  # as dsurf_main.run
    def invert(self, vsv, gamma=None, smooth_gamma=None):
        """At most control.maxiter updates from the model vsv, and gamma when it is given (free, with its
        Regularization) -> (vsv, gamma, predictions, number of updates).  self.end: why it ended (dsurf_main.ending)."""
        c, say, n = self.control, self.say, self.size
        state = self.predict(vsv, gamma)
        for it in range(1, c.maxiter + 1):
            weights = [s.weights for s in state]
            matrix, rhs = self.system(state, vsv, gamma, smooth_gamma)
            say("  iteration %d: solving the linear system (LSMR)" % it)
            rows = np.repeat(np.arange(matrix.shape[0]), np.diff(matrix.indptr))
            solution = solve(rows, matrix.indices, matrix.data, *matrix.shape, rhs)
            if solution.istop in dsurf_main.LSMR_NOT_CONVERGED:
                say("  LSMR stopped before converging: %s" % dsurf_main.LSMR_NOT_CONVERGED[solution.istop])
            update = [q.reshape(self.shape) for q in np.split(solution.x, solution.x.size // n)]
            factor = self.step_factor(update, vsv, gamma)
            before = self.objective(state, weights, vsv, gamma, smooth_gamma)
            length, gained, promised = 1.0, None, None
            for _ in range(dsurf_main.MAX_SHORTER + 1):
                vsv2, gamma2 = self.updated(vsv, gamma, [q * (factor * length) for q in update])
                change = (vsv2 - vsv)[INNER].ravel()
                if gamma is not None:
                    change = np.r_[change, (gamma2 - gamma)[INNER].ravel()]
                slope = -2 * float(rhs @ (matrix @ change.astype(float)))
                if slope >= 0:  # as in dsurf_main
                    length *= 0.5
                    continue
                if promised is None:
                    promised = -slope * (1 - length / 2) / before
                    if promised < dsurf_main.CONVERGED:
                        say("  converged: the next update would lower the objective by %.2g %%" % (100 * promised))
                        break
                try:
                    new = self.predict(vsv2, gamma2)
                except dsurf_kernels.NoVelocity as exc:  # an infinite objective
                    say("  update x %.2g does not lower the objective: %s" % (length, exc))
                    length *= 0.5
                    continue
                after = self.objective(new, weights, vsv2, gamma2, smooth_gamma)
                if after <= before + dsurf_main.SUFFICIENT_DECREASE * slope:
                    gained = 1 - after / before
                    break
                say("  update x %.2g does not lower the objective" % length)
                length, expected = dsurf_main.shorter(length, slope / length, after - before)
                if expected < dsurf_main.CONVERGED * before:
                    promised = expected / before
                    say("  converged: a shorter update would lower the objective by %.2g %%" % (100 * promised))
                    break
            if gained is None:  # a minimum within the accuracy of the forward calculation: the model is kept
                self.end = dsurf_main.ending(it - 1, c.maxiter, promised, None)
                return vsv, gamma, state, it - 1
            vsv, gamma, state = vsv2, gamma2, new
            rms = [100 * relative_rms(s.times, o) for s, o in zip(state, self.observed)]
            say("  iteration %d: relative residuals (rms) Rayleigh %.3g %%, Love %.3g %%" % (it, *rms))
            if gained < dsurf_main.CONVERGED:
                say("  converged: the update lowered the objective by %.2g %%" % (100 * gained))
                break
        self.end = dsurf_main.ending(it, c.maxiter, promised, gained)
        return vsv, gamma, state, it

    def one_vs(self):
        """The first inversion: one Vs for both waves, from the starting model -> (vs, predictions, number of updates)."""
        controls, vs, updates = [p.control for p in self.projects], self.start, 0
        wanted = [dsurf_main.stages(c) for c in controls]
        for stage in range(max(map(len, wanted))):
            for c, names in zip(controls, wanted):
                c.travel_times = names[min(stage, len(names) - 1)]
            vs, _, state, n = self.invert(vs)
            updates += n
        return vs, state, updates

    def release(self, vs, weight, damping):
        """The second inversion: from the one Vs, Vsv and gamma free (weight, damping: of gamma) -> invert."""
        return self.invert(vs, np.ones_like(vs), self.smooth_gamma(weight, damping))


def relative_rms(times, observed):
    return float(np.sqrt(np.mean((times / observed - 1) ** 2)))
