"""DSurfTomo-compatible forward model: predicted times and sensitivity matrix.

Follows the forward part of CalSurfG in DSurfTomo a651faf (MIT) for fundamental
Rayleigh or Love phase and group velocities: depth kernels of every grid column, then for each
period and source gridder, the refined-source fast marching, srtimes and rpaths
of every receiver, and the row assembly. Rows come in CalSurfG's order (period
block, source, receiver). The 2-D kernels are in dsurf_bspline, dsurf_fmm,
dsurf_source, dsurf_rays and dsurf_rows. Phase velocities and node kernels come
from ``dsurf_kernels`` unless supplied; a ``dsurf_kernels.LazyKernels`` is asked
for the partials of the columns each block's rays touch just before its rows
are assembled.

``real=np.float32`` reproduces the Fortran REAL arithmetic of the 2-D part;
``np.float64`` runs the same algorithm in double from the same REAL inputs.
"""

import time
from dataclasses import dataclass, field

import numba
import numpy as np
from numba import njit, prange
from scipy.ndimage import map_coordinates
from scipy.sparse import csr_matrix

from . import dsurf_kernels, waves
from .dsurf_bspline import gridder
from .dsurf_input import PI32
from .dsurf_kernels import Kernels  # noqa: F401  (re-exported for callers)
from .dsurf_rays import rpaths
from .dsurf_rows import assemble, cutoffs
from .dsurf_source import source_fields, srtimes
from .dsurf_terrain import slow_from_source, slow_from_times

# Fixed in CalSurfG: grid dicing, source-grid dicing and extent, Earth radius (km).
GDX = GDZ = 8
# CalSurfG.f90 ``synthetic`` computes the synthetic data on a coarser propagation grid.
SYNTHETIC_DICING = 5
SGDL = 8
SGS = 8
EARTH_KM = 6371.0
# Bytes of the receiver derivative fields (fdm) held at one time.  CalSurfG keeps one field per receiver and turns it
# into its row at once; here the sources are taken in blocks whose fields fit into this, every block's rows are
# assembled before the next block (sources are independent, so the numbers are those of one block).  Engineering
# choice: memory, not numbers.
FIELD_BLOCK_BYTES = 512e6


@dataclass
class ForwardResult:
    times: np.ndarray  # (rows,) predicted time, s, CalSurfG order
    jacobian: object  # scipy CSR (rows, parameters) d time / d Vs, or None
    rows: np.ndarray  # (rows, 3): 1-based period block, 0-based source, receiver
    file_rows: np.ndarray  # (rows,) index of the surfdata.dat row behind each predicted row
    seconds: dict = field(default_factory=dict)
    jacobian_gamma: object = None  # the same with respect to Vsh / Vsv, if the kernels have it
    without_mode: int = 0  # columns without a Love mode at some period (dsurf_kernels.Kernels)
    jacobian_cos: object = None  # d time / d(Gc/L), if azimuthal kernels were requested
    jacobian_sin: object = None  # d time / d(Gs/L), if azimuthal kernels were requested
    azim_skipped: int = 0  # interior (column, period) pairs where K_G was set to 0


def depth_kernels(depths, vs, periods, minthk, workers=1, interior_only=True):
    """Phase velocities and node partials of every column (dsurf_kernels.depth_kernels)."""
    return dsurf_kernels.depth_kernels(depths, vs, periods, minthk, workers, interior_only)


def grid_constants(control, real):
    """dvx, dvz, gox, goz in radians, computed as CalSurfG (x = colatitude; REAL pi in single precision, and in double
    the pi of the station positions, dsurf_input)."""
    pi = real(PI32) if real is np.float32 else np.pi
    dvx = real(control.dvxd) * pi / real(180.0)
    dvz = real(control.dvzd) * pi / real(180.0)
    gox = (real(90.0) - real(control.goxd)) * pi / real(180.0)
    goz = real(control.gozd) * pi / real(180.0)
    return dvx, dvz, gox, goz


@njit(cache=True)
def _source(
    F, sx, sz, rx, rz, velv, veln, gox, goz, dvx, dvz, earth, dicing, derivatives, times, fdm, metric, fdmc, fdms
):
    """Times and derivatives of one source's receivers -> status.  metric: the topography at the nodes of veln, or None."""
    gdx, gdz, sgdl, sgs = dicing
    dnx = dvx / F(gdx)
    dnz = dvz / F(gdz)
    w = veln  # what the march sees
    if metric is not None:
        w = slow_from_source(F, veln, metric, sx, sz, gox, goz, dnx, dnz, gox, goz, dnx, dnz)
        first = source_fields(F, sx, sz, velv, w, gox, goz, dvx, dvz, earth, gdx, gdz, sgdl, sgs, rx, rz, metric)
        if first[0] == 0:
            w = slow_from_times(F, veln, w, metric, first[1], sx, sz, gox, goz, dnx, dnz, sgs)
    st, ttn, ttnr, nstsr, goxr, gozr, dnxr, dnzr = source_fields(
        F, sx, sz, velv, w, gox, goz, dvx, dvz, earth, gdx, gdz, sgdl, sgs, rx, rz, metric
    )
    if st != 0:
        return st
    status = 0
    for r in range(rx.size):
        st, t = srtimes(F, sx, sz, rx[r], rz[r], ttn, w, gox, goz, dnx, dnz, earth)
        times[r] = t
        if st == 0 and derivatives:
            if fdmc is not None:
                st = rpaths(
                    F,
                    sx,
                    sz,
                    rx[r],
                    rz[r],
                    fdm[r],
                    ttn,
                    veln,
                    gox,
                    goz,
                    dnx,
                    dnz,
                    dvx,
                    dvz,
                    gdx,
                    gdz,
                    earth,
                    ttnr,
                    nstsr,
                    goxr,
                    gozr,
                    dnxr,
                    dnzr,
                    metric,
                    fdmc[r],
                    fdms[r],
                )
            else:
                st = rpaths(
                    F,
                    sx,
                    sz,
                    rx[r],
                    rz[r],
                    fdm[r],
                    ttn,
                    veln,
                    gox,
                    goz,
                    dnx,
                    dnz,
                    dvx,
                    dvz,
                    gdx,
                    gdz,
                    earth,
                    ttnr,
                    nstsr,
                    goxr,
                    gozr,
                    dnxr,
                    dnzr,
                    metric,
                )
        if st != 0:
            status = st
    return status


@njit(cache=True, parallel=True)
def _fields(
    F,
    sx,
    sz,
    svel,
    first,
    count,
    rx,
    rz,
    velv,
    veln,
    gox,
    goz,
    dvx,
    dvz,
    earth,
    dicing,
    derivatives,
    times,
    fdm,
    status,
    metric=None,
    fdmc=None,
    fdms=None,
):
    """All sources in parallel; dicing = (gdx, gdz, sgdl, sgs). Each source owns its fields and heap.
    metric: the topography at the nodes of veln, per map (dsurf_terrain)."""
    for s in prange(sx.size):
        k = svel[s]
        r = slice(first[s], first[s] + count[s])
        d = r if derivatives else slice(0, 0)
        grid = gox, goz, dvx, dvz, earth, dicing, derivatives
        if metric is None:
            if fdmc is None:
                st = _source(F, sx[s], sz[s], rx[r], rz[r], velv[k], veln[k], *grid, times[r], fdm[d], None, None, None)
            else:
                st = _source(
                    F, sx[s], sz[s], rx[r], rz[r], velv[k], veln[k], *grid, times[r], fdm[d], None, fdmc[d], fdms[d]
                )
        elif fdmc is None:
            st = _source(
                F, sx[s], sz[s], rx[r], rz[r], velv[k], veln[k], *grid, times[r], fdm[d], metric[k], None, None
            )
        else:
            st = _source(
                F, sx[s], sz[s], rx[r], rz[r], velv[k], veln[k], *grid, times[r], fdm[d], metric[k], fdmc[d], fdms[d]
            )
        if st != 0:
            status[s] = st


def terrain(control, blocks, dicing, real):
    """The metric of the topography of the period blocks (0-based) at the nodes of the propagation grid -> [block, 3,
    nnz + 1, nnx + 1] (dsurf_terrain), None without topography."""
    t = control.topography
    if t is None:
        return None
    nnx, nnz = (control.nx - 3) * dicing + 1, (control.ny - 3) * dicing + 1
    lat = control.goxd - np.arange(nnx) * control.dvxd / dicing
    lon = control.gozd + np.arange(nnz) * control.dvzd / dicing
    i, j = ((v - t[k][0]) / (t[k][1] - t[k][0]) for v, k in ((lat, "lat"), (lon, "lon")))
    at = np.meshgrid(j, i, indexing="ij")[::-1]
    out = np.zeros((len(blocks), 3, nnz + 1, nnx + 1), real)
    for n, k in enumerate(blocks):
        for c in range(3):
            out[n, c, 1:, 1:] = map_coordinates(t["metric"][k, c], at, order=1, mode="nearest")
    return out


def source_blocks(count, row_bytes, limit=None):
    """[(s0, s1)]: consecutive sources whose rows' derivative fields together stay within `limit` bytes (default
    FIELD_BLOCK_BYTES; at least one source per block)."""
    limit = FIELD_BLOCK_BYTES if limit is None else limit
    blocks, s0, held = [], 0, 0.0
    for s, n in enumerate(count):
        if s > s0 and held + n * row_bytes > limit:
            blocks.append((s0, s))
            s0, held = s, 0.0
        held += n * row_bytes
    blocks.append((s0, len(count)))
    return blocks


def _stack_rows(pieces, ncols):
    """CSR blocks of consecutive rows -> one CSR with the same data, column indices and row order."""
    nnz = sum(p.nnz for p in pieces)
    nrows = sum(p.shape[0] for p in pieces)
    data = np.empty(nnz, dtype=pieces[0].data.dtype)
    indices = np.empty(nnz, dtype=np.int32)
    indptr = np.empty(nrows + 1, dtype=np.int64)
    indptr[0] = 0
    at = 0
    row_at = 0
    for i in range(len(pieces)):
        p = pieces[i]
        pieces[i] = None  # free each block as soon as it is copied
        n = p.nnz
        m = p.shape[0]
        data[at : at + n] = p.data
        indices[at : at + n] = p.indices
        indptr[row_at + 1 : row_at + 1 + m] = p.indptr[1:].astype(np.int64) + at
        at += n
        row_at += m
    return csr_matrix((data, indices, indptr), shape=(nrows, ncols))


def _sources(measurements):
    rows = measurements.calsurfg_rows()
    starts = [i for i in range(len(rows)) if i == 0 or tuple(rows[i, :2]) != tuple(rows[i - 1, :2])]
    keys = rows[starts, :2]
    k, s = keys[:, 0] - 1, keys[:, 1]
    first = np.asarray(starts, np.int64)
    count = np.diff(np.r_[first, len(rows)])
    kk, ss, rr = rows[:, 0] - 1, rows[:, 1], rows[:, 2]
    return rows, k, s, first, count, kk, ss, rr


def forward(project, real=np.float32, workers=1, kernels=None, derivatives=True, dicing=GDX, observed=None):
    """Predicted times and (optionally) the sensitivity matrix of a dsurf_input.Project.

    dicing: propagation-grid dicing gdx = gdz (8 in CalSurfG, SYNTHETIC_DICING in its ``synthetic``).
    observed: the observed times, next to which the cycles of the times of waves are taken (None: the first arrivals).
    """
    if real not in (np.float32, np.float64):
        raise ValueError("real must be np.float32 or np.float64")
    if not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be a positive integer")
    c, m = project.control, project.measurements
    seconds = {}
    start = time.perf_counter()
    if kernels is None:
        kernels = dsurf_kernels.depth_kernels(
            project.depths, project.vs, c.periods_all, c.minthk, workers, nrc=len(c.periods_rc), wave=c.wave
        )
    seconds["depth_kernels"] = time.perf_counter() - start
    rows, k, s, first, count, kk, ss, rr = _sources(m)
    if not len(rows):
        raise ValueError("no measurements")
    # CalSurfG: velf = pvRc(:, periods(srcnum, knumi)) or pvRg(...): here the velocity map of period block knumi.
    # SWANT: for group data the travel time, the ray and its derivative are all taken in the group-velocity map, so
    # that G is the derivative of the computed times; CalSurfG traces the ray and forms the derivative
    # (-ds / v^2) in the phase-velocity map while the time comes from the group map.
    velocity_index = k
    used = np.unique(velocity_index)
    start = time.perf_counter()
    velv = np.zeros((len(used),) + kernels.phase.shape[1:], real)
    velv[:] = kernels.phase[used].astype(np.float32)  # velv = real(pv)
    veln = np.stack([gridder(real, velv[i], dicing, dicing) for i in range(len(used))])
    dvx, dvz, gox, goz = grid_constants(c, real)
    metric = terrain(c, used, dicing, real)
    nvz, nvx = c.ny - 2, c.nx - 2
    times = np.zeros(len(rows), real)
    status = np.zeros(len(first), np.int64)
    sx, sz, svel = m.scx[k, s].astype(real), m.scz[k, s].astype(real), np.searchsorted(used, velocity_index)
    rx, rz, file_rows = m.receiver_arrays(kk, ss, rr)
    rx, rz = rx.astype(real), rz.astype(real)
    azim = getattr(kernels, "azim", None) is not None
    if azim and c.travel_times == "waves":
        raise ValueError("azimuthal anisotropy is supported for ray travel times, not waves")
    row_bytes = (3 if azim else 1) * (nvz + 2) * (nvx + 2) * np.dtype(real).itemsize
    blocks = source_blocks(count, row_bytes) if derivatives else [(0, len(first))]
    # SWANT: phase times of waves (waves.py), a block per period; the group blocks follow the phase blocks
    wave_blocks = {}
    if c.travel_times == "waves":
        ends = np.searchsorted(k, np.arange(len(c.periods_rc) + 1))
        wave_blocks = {(s0, s1): c.periods_rc[p] for p, (s0, s1) in enumerate(zip(ends[:-1], ends[1:])) if s1 > s0}
        of_group = [(s0 + ends[-1], s1 + ends[-1]) for s0, s1 in source_blocks(count[ends[-1] :], row_bytes)]
        blocks = [*wave_blocks, *(of_group if ends[-1] < len(first) else [])]
    pieces, pieces_gamma, pieces_cos, pieces_sin = [], [], [], []
    seconds["fields_and_rays"] = seconds["rows"] = 0.0
    previous = numba.get_num_threads()
    numba.set_num_threads(min(workers, numba.config.NUMBA_NUM_THREADS))
    try:
        of_waves = waves.phase_times(
            [
                (
                    velv[svel[s0]],
                    veln[svel[s0]],
                    period,
                    np.repeat(np.c_[sx, sz][s0:s1], count[s0:s1], axis=0),
                    np.c_[rx, rz][r],
                    None if observed is None else observed[r],
                )
                for (s0, s1), period in wave_blocks.items()
                for r in [slice(first[s0], first[s1 - 1] + count[s1 - 1])]
            ],
            (gox, goz, dvx, dvz),
            EARTH_KM,
            (dicing, SGDL, SGS),
            workers,
            derivatives,
        )
        for s0, s1 in blocks:
            r0, r1 = first[s0], first[s1 - 1] + count[s1 - 1]
            fdmc = fdms = None
            if (s0, s1) in wave_blocks:
                times[r0:r1], fdm = next(of_waves)
            else:
                n_fdm = r1 - r0 if derivatives else 1
                fdm = np.zeros((n_fdm, nvz + 2, nvx + 2), real)
                if azim and derivatives:
                    fdmc = np.zeros((n_fdm, nvz + 2, nvx + 2), real)
                    fdms = np.zeros((n_fdm, nvz + 2, nvx + 2), real)
                _fields(
                    real,
                    sx[s0:s1],
                    sz[s0:s1],
                    svel[s0:s1],
                    first[s0:s1] - r0,
                    count[s0:s1],
                    rx[r0:r1],
                    rz[r0:r1],
                    velv,
                    veln,
                    gox,
                    goz,
                    dvx,
                    dvz,
                    real(EARTH_KM),
                    (dicing, dicing, SGDL, SGS),
                    derivatives,
                    times[r0:r1],
                    fdm,
                    status[s0:s1],
                    metric,
                    fdmc,
                    fdms,
                )
            seconds["fields_and_rays"] += time.perf_counter() - start
            bad = np.flatnonzero(status)
            if len(bad):
                i = bad[0]
                why = {
                    1: "the source lies outside the model, as DSurfTomo would stop",
                    2: "a receiver lies outside the model, as DSurfTomo would stop",
                    3: "a ray did not reach the source (its row would be a partial path)",
                }[int(status[i])]
                raise ValueError("period block %d source %d: %s" % (k[i] + 1, s[i] + 1, why))
            if derivatives:
                if hasattr(kernels, "ensure"):  # dsurf_kernels.LazyKernels: partials of the columns these rays touch
                    kernels.ensure((np.abs(fdm) > cutoffs(fdm)[:, None, None]).any(axis=0))
                start = time.perf_counter()
                pieces.append(assemble(fdm, kk[r0:r1], kernels.vs, real))
                if kernels.gamma is not None:
                    pieces_gamma.append(assemble(fdm, kk[r0:r1], kernels.gamma, real))
                if azim:
                    ftol = cutoffs(fdm)
                    pieces_cos.append(assemble(fdmc, kk[r0:r1], kernels.azim, real, ftol=ftol))
                    pieces_sin.append(assemble(fdms, kk[r0:r1], kernels.azim, real, ftol=ftol))
                seconds["rows"] += time.perf_counter() - start
            del fdm, fdmc, fdms
            start = time.perf_counter()
        ncols = nvz * nvx * (len(project.depths) - 1)
        jacobian, jacobian_gamma, jacobian_cos, jacobian_sin = (
            None if not p else p[0] if len(p) == 1 else _stack_rows(p, ncols)
            for p in (pieces, pieces_gamma, pieces_cos, pieces_sin)
        )
    finally:
        numba.set_num_threads(previous)
    return ForwardResult(
        times,
        jacobian,
        rows,
        file_rows,
        seconds,
        jacobian_gamma,
        kernels.without_mode,
        jacobian_cos,
        jacobian_sin,
        getattr(kernels, "azim_skipped", 0),
    )
