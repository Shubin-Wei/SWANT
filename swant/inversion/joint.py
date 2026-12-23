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
its starting model.  Every iteration is that of dsurf_main: rays of each wave in its own velocity maps, a Gauss-Newton
update, halved until it lowers the objective.
"""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import bmat, csr_matrix

from . import dsurf_input, dsurf_kernels, dsurf_main, dsurf_system
from .dsurf_forward import SYNTHETIC_DICING, forward
from .least_squares import solve
from .model_regularization import Regularization, smoothing_scale

INNER = (slice(None, -1), slice(1, -1), slice(1, -1))  # the inverted nodes of a model [depth, y, x]


@dataclass
class Prediction:
    """The travel times of one wave in a model, their Huber weights and the weighted derivatives of their logarithms
    with respect to Vsv and (when it is free) gamma."""

    times: np.ndarray
    weights: np.ndarray
    matrices: list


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

    def forward(self, project, vsv, gamma):
        """Travel times and derivatives of one wave (gamma None: isotropic)."""
        c = project.control
        gamma = gamma if c.wave == "love" else None
        kernels = dsurf_kernels.LazyKernels(
            project.depths, vsv, c.periods_rc, c.minthk, self.workers, vp_vs=self.vp_vs, wave=c.wave, gamma=gamma
        )
        model = dsurf_input.Project(c, project.measurements, project.depths, vsv)
        return forward(model, dsurf_main.REAL_FORWARD, self.workers, kernels)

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
        self.say("  depth kernels and ray tracing")
        out = []
        for p, observed in zip(self.projects, self.observed):
            f = self.forward(p, vsv, gamma)
            times, scale = f.times.astype(np.float32), np.maximum(observed.astype(float), 1e-6)
            relative = ((observed - times) / scale).astype(np.float32)
            w = dsurf_system.huber_weights(relative, p.control.threshold, p.measurements.row_periods())[0].astype(float)
            matrices = [
                csr_matrix((g.data * np.repeat(w / scale, np.diff(g.indptr)), g.indices, g.indptr), g.shape)
                for g in (f.jacobian, f.jacobian_gamma)
                if g is not None
            ]
            out.append(Prediction(times.astype(float), w, matrices))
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

    def invert(self, vsv, gamma=None, smooth_gamma=None):
        """At most control.maxiter updates from the model vsv, and gamma when it is given (free, with its
        Regularization) -> (vsv, gamma, predictions, number of updates)."""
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
            step = np.clip(solution.x[:n], -dsurf_main.MAX_STEP, dsurf_main.MAX_STEP).reshape(self.shape)
            before = self.objective(state, weights, vsv, gamma, smooth_gamma)
            for halving in range(dsurf_main.MAX_HALVINGS + 1):
                following = "half of it is tried" if halving < dsurf_main.MAX_HALVINGS else "the model is kept"
                vsv2, gamma2 = vsv.copy(), None
                vsv2[INNER] = np.clip(vsv[INNER] + step * 0.5**halving, c.minvel, c.maxvel)
                change = (vsv2 - vsv)[INNER].ravel()
                if gamma is not None:
                    gamma2 = gamma.copy()
                    gamma2[INNER] = gamma[INNER] + solution.x[n:].reshape(self.shape) * 0.5**halving
                    change = np.r_[change, (gamma2 - gamma)[INNER].ravel()]
                slope = -2 * float(rhs @ (matrix @ change.astype(float)))
                if halving == 0 and abs(slope) / 2 < dsurf_main.CONVERGED * before:
                    say(
                        "  converged: the next update would lower the objective by %.2g %%" % (50 * abs(slope) / before)
                    )
                    return vsv, gamma, state, it - 1
                try:
                    new = self.predict(vsv2, gamma2)
                except dsurf_kernels.NoVelocity as exc:  # an infinite objective
                    say("  update x %g does not lower the objective: %s; %s" % (0.5**halving, exc, following))
                    continue
                after = self.objective(new, weights, vsv2, gamma2, smooth_gamma)
                if after <= before + dsurf_main.SUFFICIENT_DECREASE * slope and slope < 0:
                    break
                say("  update x %g does not lower the objective: %s" % (0.5**halving, following))
            else:  # a minimum within the accuracy of the forward calculation: the model is kept
                return vsv, gamma, state, it - 1
            vsv, gamma, state = vsv2, gamma2, new
            rms = [100 * relative_rms(s.times, o) for s, o in zip(state, self.observed)]
            say("  iteration %d: relative residuals (rms) Rayleigh %.3g %%, Love %.3g %%" % (it, *rms))
        return vsv, gamma, state, c.maxiter

    def release(self, vs, weight, damping):
        """The second inversion: from the one Vs, Vsv and gamma free (weight, damping: of gamma) -> invert."""
        return self.invert(vs, np.ones_like(vs), self.smooth_gamma(weight, damping))


def relative_rms(times, observed):
    return float(np.sqrt(np.mean((times / observed - 1) ** 2)))
