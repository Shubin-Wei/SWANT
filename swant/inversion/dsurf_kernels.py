"""Depth kernels of the grid columns for the DSurfTomo-compatible forward.

The period axis is CalSurfG's period blocks: the first nrc periods are phase velocities (depthkernel with igr = 0),
the others group velocities (igr = 1), all of one wave: Rayleigh, or Love with ``wave="love"``; ``phase`` then holds
the velocity of each block.

DSurfTomo a651faf (MIT), CalSurfG.f90 ``depthkernel`` and ``caldespersion``: for each (longitude, latitude) column
the phase velocity of the Brocher (2005) model and, for each node, the derivative of the phase velocity with respect
to its Vs.  The phase velocities are DSurfTomo's own numbers (``dsurf_disp96``, its surfdisp96.f and
refineGrid2LayerMdl statement by statement, REAL where the Fortran is REAL; bit for bit against the Fortran at the
same root-search step, tests/test_surfdisp96_group.py; SWANT's step is 0.0005 km/s, see dsurf_disp96).  The derivative is SWANT's since 2.0.1: along the Brocher relation (Vp and density
of the node follow its Vs), two dispersion calculations per node where DSurfTomo perturbs Vs, Vp and density one at
a time (``dsurf_disp96.column_kernel``; the same sum by the chain rule).

Radial anisotropy (SWANT): with gamma, the Vsh / Vsv of every node (Love; dsurf_disp96), the model is Vsv, a column is
known by both, and the partials are those with respect to Vsv at constant gamma (``vs``) and to gamma at constant
Vsv (``gamma``).

Less work than the Fortran loop, the same numbers where CalSurfG reads them:

- identical columns are solved once (the model is REAL, so equal columns give equal results);
- partials are computed only where CalSurfG uses them: the interior columns (the frame columns enter the
  travel-time grid through their phase velocity only) and the nodes above the last depth (the last depth is not a
  parameter).  Unused partials are left at zero; ``LazyKernels`` computes them only for the columns the rays touch;
- columns run in a thread pool; the column code is compiled with ``nogil``.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from . import dsurf_disp96 as D

F4 = np.float32


@dataclass
class Kernels:
    """Phase velocity (periods, ny, nx) and node partials with respect to Vs along the Brocher relation (periods, ny,
    nx, nz) in double; gamma: the partials with respect to Vsh / Vsv, if the model has it; without_mode: how many interior
    columns have no Love mode at some period; azim: azimuthal anisotropy node kernels K_G (periods, ny, nx, nz) in
    double, if requested; azim_skipped: interior (column, period) pairs where K_G was set to 0 because
    _channel_decay exceeded CHANNEL_DECAY or the derivative was non-finite."""

    phase: np.ndarray
    vs: np.ndarray
    gamma: np.ndarray = None
    without_mode: int = 0
    azim: np.ndarray = None
    azim_skipped: int = 0


def _azim_mode(azim, wave, nrc, n_periods, gamma):
    """Validate and normalize ``azim`` -> None (off) or bool (bc_equal_gc)."""
    if not azim:
        return None
    if wave != "rayleigh":
        raise ValueError("azimuthal anisotropy is supported for Rayleigh waves only")
    if nrc < n_periods:
        raise ValueError("azimuthal anisotropy is supported for phase velocities only")
    if gamma is not None:
        raise ValueError("azimuthal and radial anisotropy cannot be enabled together")
    if azim in (True, "ratio"):
        return False
    if azim == "equal":
        return True
    raise ValueError("azim must be False, True, 'ratio', or 'equal'")


def _inputs(depths, vs, periods, minthk, workers):
    vs = np.asarray(vs)
    if vs.ndim != 3:
        raise ValueError("model must be (nz, ny, nx)")
    if not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be a positive integer")
    vs = np.asarray(vs, F4)
    if not np.all(np.isfinite(vs)) or np.any(vs <= 0):
        raise ValueError("model must be finite positive Vs")
    z = np.ascontiguousarray(depths, F4)
    if z.ndim != 1 or z.size != vs.shape[0] or z[0] != 0 or np.any(np.diff(z) <= 0):
        raise ValueError("depths must start at zero and strictly increase (km), one per model depth")
    t = np.ascontiguousarray(periods, np.float64)
    return z, vs, t, F4(minthk)


def _columns(vs, gamma):
    """The columns [2 nz or nz, ny, nx] that tell the models apart: Vs, or Vsv and below it gamma."""
    if gamma is None:
        return vs
    gamma = np.asarray(gamma, F4)
    if gamma.shape != vs.shape or not np.all(gamma > 0):
        raise ValueError("gamma must be positive, one value per node of the model")
    return np.concatenate([vs, gamma])


class NoVelocity(RuntimeError):
    """A column of the model has no Rayleigh mode at some period, or its root was not found."""


def _checked(cg, periods):
    if not np.all(cg > 0) or not np.all(np.isfinite(cg)):
        bad = np.asarray(periods)[~(cg > 0)]
        raise NoVelocity(
            "surfdisp96 found no (or no positive) velocity at %s s (DSurfTomo: 'improper initial value in disper - "
            "no zero found'; it would continue with 0)" % bad
        )
    return cg


def _split(z, col):
    """Vs (Vsv) and gamma (or None) of one column of _columns."""
    return col[: z.size], col[z.size :] if col.size > z.size else None


def _roots(z, col, mt, t, nrc, vp_vs=0.0, wave="rayleigh"):
    """caldespersion of one column (of _columns): phase velocities of the first nrc periods, group velocities of
    the others (igr 0 / 1) -> [(igr, periods slice, dsurf_disp96.column_roots)] of the blocks with periods."""
    blocks = ((0, slice(0, nrc)), (1, slice(nrc, t.size)))
    love = wave == "love"
    vs, gamma = _split(z, col)
    return [
        (igr, sl, D.column_roots(z, vs, mt, t[sl], igr, vp_vs, love, gamma)) for igr, sl in blocks if sl.start < sl.stop
    ]


def _velocity(z, col, roots, n, wave):
    """The velocities [n periods] of _roots; a Love wave without a mode: dsurf_disp96.beyond_cutoff."""
    out = np.empty(n)
    for _, sl, r in roots:
        out[sl] = r[0]
    if wave == "love":
        D.beyond_cutoff(out, z, *_split(z, col))
    return out


def _kernel(z, col, mt, t, nrc, nodes, s, roots=None, vp_vs=0.0, wave="rayleigh"):
    """Velocities and node partials (into s [periods, nz]; with gamma [2, periods, nz], its own second) of one column:
    depthkernel with igr 0, then 1; roots: its _roots when already computed (the dispersion roots are then not searched
    again)."""
    vs, gamma = _split(z, col)
    love = wave == "love"
    roots = _roots(z, col, mt, t, nrc, vp_vs, wave) if roots is None else roots
    for igr, sl, r in roots:
        if love:  # partials 0 where there is no mode: the last periods (dsurf_disp96)
            n = np.count_nonzero(r[0])
            sl, r = slice(sl.start, sl.start + n), [q[:n] for q in r]
        if gamma is None:
            D.column_kernel(z, vs, mt, t[sl], nodes, s[sl], igr, r, vp_vs, love)
        else:
            D.column_kernel(z, vs, mt, t[sl], nodes, s[0, sl], igr, r, vp_vs, love, gamma, s[1, sl])
    return _velocity(z, col, roots, t.size, wave)


def _map(job, n, workers):
    first = job(0)  # compile / warm the Numba code before the threads enter it
    if workers == 1:
        return [first] + [job(i) for i in range(1, n)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [first] + list(pool.map(job, range(1, n)))


def _azim_kernel(z, col, mt, t, nodes, sg, roots, vp_vs, bc_equal_gc):
    """Compute azimuthal anisotropy kernels K_G for one column using its phase-velocity roots -> skipped count."""
    from .dsurf_sregn import azimuthal_kernels_from_roots

    vs, _ = _split(z, col)
    _, _, r = roots[0]
    return int(azimuthal_kernels_from_roots(z, vs, mt, t, nodes, sg, r[1], vp_vs, bc_equal_gc))


def depth_kernels(
    depths, vs, periods, minthk, workers=1, interior_only=True, nrc=None, vp_vs=0.0, wave="rayleigh", azim=False
):
    """Velocities and node partials of every column of a (nz, ny, nx) REAL model, as CalSurfG reads them.

    nrc: the first nrc periods are phase velocities, the others group velocities (default: all phase).
    vp_vs: Vp / Vs (inv.vp_vs_ratio; 0: Brocher 2005, dsurf_disp96.materials).
    interior_only=False computes partials for every column and node (depthkernel's full loop, for comparisons).
    azim: False (default), True/'ratio' (Bc/A = Gc/L), or 'equal' (Bc = Gc).
    """
    z, vs, t, mt = _inputs(depths, vs, periods, minthk, workers)
    nrc = t.size if nrc is None else int(nrc)
    bc_equal_gc = _azim_mode(azim, wave, nrc, t.size, None)
    nz, ny, nx = vs.shape
    columns = vs.reshape(nz, -1).T
    interior = np.zeros((ny, nx), bool)
    interior[1:-1, 1:-1] = True
    wanted = np.ones(ny * nx, bool) if not interior_only else interior.ravel()
    # One job per distinct (column, needs partials); the partial job also yields the phase.
    keys = np.concatenate([columns.view(np.int32), wanted[:, None].astype(np.int32)], axis=1)
    unique, first_of, inverse = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    inverse = np.asarray(inverse).ravel()
    nodes = nz if not interior_only else nz - 1

    def job(i):
        col = np.ascontiguousarray(columns[first_of[i]])
        if unique[i, -1]:
            s = np.zeros((len(t), nz))
            roots = _roots(z, col, mt, t, nrc, vp_vs, wave)
            c = _checked(_kernel(z, col, mt, t, nrc, nodes, s, roots=roots, vp_vs=vp_vs, wave=wave), t)
            if bc_equal_gc is not None:
                sg = np.zeros((len(t), nz))
                sk = _azim_kernel(z, col, mt, t, nodes, sg, roots, vp_vs, bc_equal_gc)
                return c, s, sg, sk
            return c, s, None, 0
        return _checked(_velocity(z, col, _roots(z, col, mt, t, nrc, vp_vs, wave), t.size, wave), t), None, None, 0

    results = _map(job, len(unique), workers)
    phase = np.empty((len(unique), len(t)))
    partials = np.zeros((len(unique), len(t), nz))
    azim_partials = None if bc_equal_gc is None else np.zeros((len(unique), len(t), nz))
    skipped_unique = np.zeros(len(unique), np.int64)
    for i, (c, p, sg, sk) in enumerate(results):
        phase[i] = c
        if p is not None:
            partials[i] = p
        if sg is not None:
            azim_partials[i] = sg
            skipped_unique[i] = sk
    phase = phase[inverse].T.reshape(len(t), ny, nx)
    partials = partials[inverse].reshape(ny, nx, len(t), nz).transpose(2, 0, 1, 3)
    if azim_partials is None:
        return Kernels(phase, np.ascontiguousarray(partials))
    azim_partials = azim_partials[inverse].reshape(ny, nx, len(t), nz).transpose(2, 0, 1, 3)
    skipped_total = int(skipped_unique[inverse].sum())
    return Kernels(
        phase, np.ascontiguousarray(partials), azim=np.ascontiguousarray(azim_partials), azim_skipped=skipped_total
    )


class LazyKernels(Kernels):
    """Phase velocities of every column at once, node partials only for the columns asked for (``ensure``).

    A row of G uses the partials of a column only where the receiver derivative field of its ray is above
    its cutoff (dsurf_rows); everywhere else the partials are multiplied by nothing.  The forward asks for the columns its rays
    touch, block by block, so the columns no ray reaches (on the areal waveform synthetic used to develop 2.0.1
    62 % of the nodes had no data) cost no dispersion calculations, and G is the same as with every column's
    partials.  Equal columns are solved once, across the blocks as well, and the partials start from the dispersion
    roots of the phase velocities (searched once per column).  seconds: the time spent on partials.  gamma: Vsh / Vsv
    of the nodes (module text)."""

    def __init__(
        self, depths, vs, periods, minthk, workers=1, nrc=None, vp_vs=0.0, wave="rayleigh", gamma=None, azim=False
    ):
        self._z, self._vs, self._t, self._mt = _inputs(depths, vs, periods, minthk, workers)
        self._workers = workers
        self._nrc = self._t.size if nrc is None else int(nrc)
        self._bc_equal_gc = _azim_mode(azim, wave, self._nrc, self._t.size, gamma)
        nz, ny, nx = self._vs.shape
        self._vp_vs, self._wave = vp_vs, wave
        phase, self._roots = _phase_and_roots(depths, vs, periods, minthk, workers, self._nrc, vp_vs, wave, gamma)
        self._columns = _columns(self._vs, gamma)
        lost = {key for key, blocks in self._roots.items() if not all(r[0].all() for _, _, r in blocks)}
        inner = self._columns[:, 1:-1, 1:-1].reshape(len(self._columns), -1).T
        self.without_mode = sum(c.tobytes() in lost for c in inner) if lost else 0
        shape = (len(self._t), ny, nx, nz)
        azim_arr = None if self._bc_equal_gc is None else np.zeros(shape)
        super().__init__(phase, np.zeros(shape), None if gamma is None else np.zeros(shape), azim=azim_arr)
        self.done = np.zeros((ny, nx), bool)
        self._cache = {}
        self.seconds = 0.0

    def ensure(self, columns):
        """Partials of the interior columns where `columns` ([ny, nx] bool) is True and not yet computed."""
        import time

        start = time.perf_counter()
        nz, ny, nx = self._vs.shape
        want = np.asarray(columns, bool).copy()
        want[[0, -1], :] = False  # the frame columns enter only through their phase velocity
        want[:, [0, -1]] = False
        want &= ~self.done
        jj, ii = np.nonzero(want)
        keys = [self._columns[:, j, i].tobytes() for j, i in zip(jj, ii)]
        todo = sorted({k for k in keys if k not in self._cache})

        def job(n):
            col = np.frombuffer(todo[n], np.float32).copy()
            s = np.zeros((len(self._t), nz) if self.gamma is None else (2, len(self._t), nz))
            roots = self._roots[todo[n]]
            _checked(
                _kernel(self._z, col, self._mt, self._t, self._nrc, nz - 1, s, roots, self._vp_vs, self._wave), self._t
            )
            if self._bc_equal_gc is None:
                return s
            sg = np.zeros((len(self._t), nz))
            sk = _azim_kernel(self._z, col, self._mt, self._t, nz - 1, sg, roots, self._vp_vs, self._bc_equal_gc)
            return s, sg, sk

        if todo:
            for key, s in zip(todo, _map(job, len(todo), self._workers)):
                self._cache[key] = s
        for j, i, key in zip(jj, ii, keys):
            if self._bc_equal_gc is not None:
                s, sg, sk = self._cache[key]
                self.vs[:, j, i, :] = s
                self.azim[:, j, i, :] = sg
                self.azim_skipped += sk
            elif self.gamma is None:
                self.vs[:, j, i, :] = self._cache[key]
            else:
                self.vs[:, j, i, :], self.gamma[:, j, i, :] = self._cache[key]
        self.done |= want
        self.seconds += time.perf_counter() - start


def _phase_and_roots(depths, vs, periods, minthk, workers=1, nrc=None, vp_vs=0.0, wave="rayleigh", gamma=None):
    """phase_velocities and {column bytes: its _roots}."""
    z, vs, t, mt = _inputs(depths, vs, periods, minthk, workers)
    nrc = t.size if nrc is None else int(nrc)
    ny, nx = vs.shape[1:]
    columns = _columns(vs, gamma)
    columns = columns.reshape(len(columns), -1).T
    unique, first_of, inverse = np.unique(columns.view(np.int32), axis=0, return_index=True, return_inverse=True)
    inverse = np.asarray(inverse).ravel()
    cols = [np.ascontiguousarray(columns[i]) for i in first_of]
    roots = _map(lambda i: _roots(z, cols[i], mt, t, nrc, vp_vs, wave), len(cols), workers)
    phase = np.array([_checked(_velocity(z, col, r, t.size, wave), t) for col, r in zip(cols, roots)])
    return phase[inverse].T.reshape(len(t), ny, nx), {c.tobytes(): r for c, r in zip(cols, roots)}


def phase_velocities(depths, vs, periods, minthk, workers=1, nrc=None, vp_vs=0.0, wave="rayleigh", gamma=None):
    """Velocity (periods, ny, nx) only, as CalSurfG's caldespersion (synthetic data); the first nrc periods phase,
    the others group velocities (default: all phase); gamma: Vsh / Vsv of the nodes (module text)."""
    return _phase_and_roots(depths, vs, periods, minthk, workers, nrc, vp_vs, wave, gamma)[0]
