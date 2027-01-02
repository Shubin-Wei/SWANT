"""1-D models: Rayleigh or Love phase and group velocities of a node model, the average curves, depth nodes, and the 1-D
inversion that gives the starting model of the 3-D inversion.

Node model: Vs at depth nodes, linear in between, the last node a half-space (DSurfTomo's model; Fang et al. 2015);
Vp and density from Vs by Brocher (2005), as DSurfTomo does (Vp = inv.vp_vs_ratio x Vs when that is given).  The phase velocities come from DSurfTomo's own
surfdisp96 (swant.inversion.dsurf_disp96), so the starting model, the reference curve from a model, and the 3-D
inversion use one forward calculation.
"""

import numpy as np

from ..config import VS_LIMIT
from ..resources import one_blas_thread

MAX_PERIODS = 80  # NP of surfdisp96
MAX_LAYERS = 200  # NL of refineGrid2LayerMdl: every node interval becomes minthk + 1 sublayers
MINTHK = 3  # sublayers per node interval for the depth kernels (DSurfTomo's manual default; its range 2-5)


def phase_velocity(depths, vs, periods, minthk=MINTHK, igr=0, vp_vs=0.0, wave="rayleigh"):
    """Fundamental Rayleigh or Love (wave) phase (igr = 0) or group (igr = 1) velocity (km/s) of the node model at the
    periods (s), in the order given; 0 where surfdisp96 finds no root.  vp_vs: dsurf_disp96.materials (0: Brocher)."""
    from .dsurf_disp96 import column_phase

    z = np.asarray(depths, np.float32)
    v = np.asarray(vs, np.float32)
    t = np.asarray(periods, np.float64)
    if z.ndim != 1 or z.shape != v.shape or z.size < 2 or z[0] != 0 or np.any(np.diff(z) <= 0):
        raise ValueError("a node model needs depths from 0, increasing, and one Vs per depth (at least two nodes)")
    if not (np.all(np.isfinite(v)) and np.all(v > 0) and np.all(t > 0)):
        raise ValueError("Vs and periods must be positive")
    if v.max() > VS_LIMIT:
        raise ValueError(
            "Vs of %g km/s: above %g km/s the relations of Brocher (2005) give no physical Vp and density; is the model"
            " in km/s?" % (v.max(), VS_LIMIT)
        )
    if t.size > MAX_PERIODS:
        raise ValueError("at most %d periods at a time (surfdisp96)" % MAX_PERIODS)
    if (z.size - 1) * (minthk + 1) + 1 > MAX_LAYERS:
        raise ValueError("at most %d depth nodes (DSurfTomo's layer limit)" % ((MAX_LAYERS - 1) // (minthk + 1) + 1))
    order = np.argsort(t, kind="stable")  # surfdisp96 solves the periods in increasing order
    out = np.empty(t.size)
    out[order] = column_phase(z, v, np.float32(minthk), np.ascontiguousarray(t[order]), igr, vp_vs, wave == "love")
    return out


def velocity(depths, vs, periods, group, vp_vs=0.0, wave="rayleigh"):
    """Phase velocities where group is False, group velocities where it is True (in the order given); a Love wave
    without a mode: that of the 3-D inversion (dsurf_disp96.beyond_cutoff)."""
    from .dsurf_disp96 import beyond_cutoff

    group = np.broadcast_to(np.asarray(group, bool), np.shape(periods))
    t = np.asarray(periods, float)
    out = np.empty(t.size)
    for igr in (0, 1):
        m = group == bool(igr)
        if m.any():
            out[m] = phase_velocity(depths, vs, t[m], igr=igr, vp_vs=vp_vs, wave=wave)
    if wave == "love":
        beyond_cutoff(out, np.asarray(depths, np.float32), np.asarray(vs, np.float32))
    return out


def read_node_model(path):
    """Two columns depth_km Vs_km/s, separated by blanks or commas, an optional header line (as swant inv's
    start_model.csv) -> (depths, vs)."""
    with open(path) as fh:
        rows = [ln.replace(",", " ").split() for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    try:
        float(rows[0][0])
    except (IndexError, ValueError):
        rows = rows[1:]  # header
    try:
        a = np.array([[float(v) for v in r[:2]] for r in rows], ndmin=2)
    except ValueError:
        raise ValueError("%s: two columns depth_km Vs_km/s" % path) from None
    if a.shape[1] < 2 or a[0, 0] != 0 or np.any(np.diff(a[:, 0]) <= 0) or np.any(a[:, 1] <= 0):
        raise ValueError("%s: two columns depth_km Vs_km/s, depths from 0 and increasing, Vs > 0" % path)
    return a[:, 0], a[:, 1]


def average_curve(period, velocity, min_pairs):
    """Median velocity of each period over the pairs that have one -> rows (period, velocity, pairs)."""
    rows = []
    ok = np.isfinite(velocity)
    for t in np.unique(period[ok]):
        v = velocity[ok & (period == t)]
        if v.size >= min_pairs:
            rows.append((float(t), float(np.median(v)), int(v.size)))
    return np.array(rows).reshape(-1, 3)


def by_pair(period, velocity, pairs, periods):
    """The velocities as a table [pair, period], NaN without one, and the pairs [n, 2]."""
    names, row = np.unique(pairs, axis=0, return_inverse=True)
    table, column = np.full((len(names), len(periods)), np.nan), np.searchsorted(periods, period)
    use = np.isfinite(velocity) & np.isin(period, periods)
    table[row.ravel()[use], column[use]] = velocity[use]
    return table, names


def same_pairs(table, weight=None):
    """The average curve of by_pair's table without the steps that come from other pairs at other periods: each velocity
    is taken as that of its period times a factor of its pair, and both are found by least squares in logarithms (the
    two-way layout of statistics).  A pair without a value at some period still counts there, through its factor.

    On a line that crosses a basin the long and the short periods can be measured on different ground; the mean or the
    median of the pairs of each period then makes a curve that no ground has.  With the same pairs at all periods the
    curve is their geometric mean, and a wrong value shifts its own period only.  weight: how often each pair counts."""
    weight = np.ones(len(table)) if weight is None else weight
    has = np.isfinite(table)
    log = np.where(has, np.log(np.where(has, table, 1)), 0)
    # RIDGE keeps the mean factor at 1, also apart for periods that no pair connects with the others
    share = weight / (has.sum(axis=1) + RIDGE)
    a = np.diag(weight @ has) - (has.T * share) @ has
    return np.exp(np.linalg.solve(a, weight @ log - (has.T * share) @ log.sum(axis=1)))


RIDGE = 1e-3  # values of 1 that a pair's factor is held by


def depth_nodes(avg):
    """Depth nodes from 0 in steps of max(a quarter of the shortest wavelength, a quarter of the depth), to the first
    node past the longest wavelength (the last node: the fixed half-space).

    The shortest wavelength limits the thinnest layer the data can resolve and the vertical resolution of surface
    waves decreases with depth.  The model goes on below the investigation depth, usually half the longest wavelength
    (Foti et al. 2018, sect. 4.2.3), because the half-space is not inverted: the sensitivity there has to be near 0,
    or what the waves say about it is put into the nodes above (Koch et al. 2020, GJI).  Of the sensitivity of the
    longest wave, a half-space at half its wavelength holds 31-37 % (Rayleigh phase velocity; group velocity 25-45 %),
    at the wavelength 1-4 % (7-14 %); Love waves sense less deep.  The figures end at half the longest wavelength
    (plotting.inv_figures.drawn).

    Round depths: the first step is a quarter of the shortest wavelength rounded to 1, 2 or 5 x 10^k, the nodes below
    five such steps are a quarter deeper rounded to 1, 1.5, 2, 3, 4, 5, 7.5 x 10^k (geo.ROUND, the round numbers of the
    inversion frequencies; neighbours 25-50 % apart)."""
    from ..geo import ROUND, nice_number

    lam = avg[:, 0] * avg[:, 1]
    dz0, longest = nice_number(float(lam.min()) / 4, "nearest", (1.0, 2.0, 5.0)), float(lam.max())
    z = [0.0]
    while z[-1] <= longest + 1e-9:
        if z[-1] < 4 * dz0 - 1e-9:
            nxt = round(z[-1] + dz0, 6)
        else:
            nxt = nice_number(1.25 * z[-1], "nearest", ROUND)
        z.append(float("%.6g" % nxt))
    return np.array(z)


# RMS relative velocity misfit per unit gradient of ln Vs.  The average curve of paths through different structures is up
# to about 1 % off that of any 1-D model, and a closer fit makes Vs oscillate with depth; a smooth model that fits as well
# as the curve deserves is taken (Constable et al. 1987).  Rayleigh waves, five layered models: with errors of 0.5-1 % of
# the curve 0.01 leaves 2-7 % error in Vs (0.003: 5-12 %) and keeps 60 % of the contrast of a low-velocity layer of 20 %
# (0.003: 80 %), which 0.03 smooths away; the 3-D inversion fits both as well and changes the contrast little
SMOOTH = {"rayleigh": 0.01, "love": 0.03}
DAMP = 0.015  # damping of each Gauss-Newton step in the same units as the data rows
ITERATIONS = 14
MAX_STEP = 0.15  # largest change of ln Vs per step
MAX_HALVINGS = 8  # of a step to a model without a fundamental mode at some period
CONVERGED = 1e-5  # stop when no step changes ln Vs by more
# Vs = factor x the average velocity v at the depth v T / divisor where the inversion starts.  Rayleigh: Foti et al.
# (2018).  Love waves sense shallower: lambda / 4 in velocities growing as a power of the depth (Haney & Tsai 2020,
# quoted by Muir et al. 2022), where Vs is close to the Love phase velocity itself (six models, gradients to layers:
# rms 8 % from Vs = c; 10 % with the Rayleigh rule)
START_RULE = {"rayleigh": (3, 1.1), "love": (4, 1.0)}  # wave: divisor, factor


def love_half_space(lam, v, group, depth):
    """Lowest Vs of the half-space at depth for Love waves of the wavelengths lam and velocities v: the power law of
    START_RULE through all of them (least squares in logarithms; phase velocities where there are any), continued to
    the depth.

    A Love wave exists only while it is slower than the half-space, which the 3-D inversion keeps: no path gets faster
    than it.  The longest periods have the fewest pairs; a power law through the last two alone gave a half-space no
    faster than the average velocity where the last average was a little low."""
    k = ~group if np.any(~group) else group
    divisor, factor = START_RULE["love"]
    x, y = np.log(lam[k]), np.log(factor * v[k])
    exponent = max(np.polyfit(x, y, 1)[0], 0.0) if len(x) > 1 else 0.0
    return float(np.exp(y.mean() + exponent * (np.log(max(divisor * depth, lam[k].max())) - x.mean())))


@one_blas_thread  # as dsurf_main.run
def invert1d(T, d, z, log=print, group=False, vp_vs=0.0, wave="rayleigh"):
    """Gauss-Newton on m = ln Vs of the node model at depths z fitting the velocities d at periods T (phase
    velocities, or group velocities where group is True).

    Each step minimises |G dm - r|^2 + |S R (m + dm)|^2 + DAMP^2 |dm|^2: R is the gradient of ln Vs over the
    depth normalised by half the longest wavelength (by the model depth, a deeper half-space would smooth more), and S = SMOOTH / (1 + (R m / s)^2)^(1/4) makes the penalty a pseudo-Huber
    one (quadratic for small gradients, linear for large ones; Charbonnier et al. 1997), so a velocity step stays
    between two nodes instead of being spread out; s, the gradient where it turns linear, is the range of ln v of
    the data.  The model itself is smoothed ("jumping", Shaw & Orcutt 1985; Constable et al. 1987), so the result
    does not drift with the number of iterations.  Start: Vs = 1.1 v at the depth v T / 3 of each average velocity v (the
    wavelength-depth approximation used for initial models, Foti et al. 2018; Love: START_RULE), constant above the
    shallowest and below the deepest of these depths; a uniform start went astray on group velocities, whose kernels
    change sign with depth.  Love: the half-space starts at love_half_space and does not fall below it.
    The data residual and its Jacobian are divided by the observed velocities and sqrt(number of periods).
    The Jacobian is a forward difference of 1 % in Vs.  A step to a model without a fundamental mode at some period is
    halved, as in the 3-D inversion.  -> (vs, predicted velocities, rms in km/s per iteration)."""
    from .dsurf_kernels import NoVelocity

    z = np.asarray(z, float)
    group = np.broadcast_to(np.asarray(group, bool), np.shape(T))
    nz = len(z)
    lam = d * T
    o = np.argsort(lam)
    divisor, factor = START_RULE[wave]
    vs = np.interp(z, lam[o] / divisor, factor * d[o])
    lowest = np.full(nz, -np.inf)  # of ln Vs
    if wave == "love":
        vs[-1] = max(vs[-1], love_half_space(lam, d, group, z[-1]))
        lowest[-1] = np.log(vs[-1])
    width = np.diff(z) / (lam.max() / 2)
    R = np.diff(np.eye(nz), axis=0) / np.sqrt(width[:, None])  # gradient over the normalised depth
    transition = np.ptp(np.log(d))
    data_scale = 1.0 / (d * np.sqrt(len(T)))
    hist = []

    def linearized(vs):
        g = velocity(z, vs, T, group, vp_vs, wave)
        if np.any(g <= 0):
            raise NoVelocity("1-D forward calculation failed at the periods %s" % T[g <= 0])
        G = np.zeros((len(T), nz))
        for j in range(nz):
            v2 = vs.copy()
            v2[j] *= 1.01
            g2 = velocity(z, v2, T, group, vp_vs, wave)
            if np.any(g2 <= 0):  # a root not found: 0, which would make this column of G meaningless
                raise NoVelocity(
                    "1-D forward calculation failed at the periods %s (Vs of node %d + 1 %%)" % (T[g2 <= 0], j)
                )
            G[:, j] = (g2 - g) / 0.01
        return g, G

    g, G = linearized(vs)
    for it in range(ITERATIONS):
        r = d - g
        slope = (R @ np.log(vs)) / np.sqrt(width)
        robust = np.full(nz - 1, SMOOTH[wave])
        if transition > 0:
            robust /= np.sqrt(np.hypot(1.0, slope / transition))
        A = np.vstack([data_scale[:, None] * G, robust[:, None] * R, DAMP * np.eye(nz)])
        b = np.concatenate([data_scale * r, -robust * (R @ np.log(vs)), np.zeros(nz)])
        dm = np.clip(np.linalg.lstsq(A, b, rcond=None)[0], -MAX_STEP, MAX_STEP)
        dm = np.maximum(dm, lowest - np.log(vs))
        dm = np.minimum(dm, np.log(VS_LIMIT / 1.02) - np.log(vs))  # room for the 1 % of the Jacobian
        hist.append(float(np.sqrt(np.mean(r**2))))
        for halving in range(MAX_HALVINGS + 1):  # a period without a velocity: half the step
            step = dm * 0.5**halving
            try:
                g, G = linearized(vs * np.exp(step))
                break
            except NoVelocity:
                continue
        else:  # as the 3-D inversion: no acceptable step, the model is kept
            break
        vs = vs * np.exp(step)
        if np.abs(step).max() < CONVERGED:
            break
    pred = g
    log(
        "  1-D inversion: %d iterations, relative rms misfit %.3f %%, Vs %.3f-%.3f km/s"
        % (len(hist), 100 * np.linalg.norm(data_scale * (d - pred)), vs.min(), vs.max())
    )
    return vs, pred, hist


@one_blas_thread
def monotonic_fit(T, d, z, vs, iterations, error, vp_vs=0.0):
    """Fit the same Rayleigh phase curve with non-decreasing Vs (Wathelet 2008, sect. 2.3).

    The parameters are ln Vs at the surface and nonnegative successive differences of ln Vs.
    Damped Gauss-Newton with bounded linear least squares (BVLS), and a line search on the data
    residual alone. No depth smoothing is imposed on this alternative: a satisfactory fit by
    any monotone model is enough to make the low-velocity layer ambiguous. The initial model is
    the isotonic projection of the ordinary fit in log Vs, and the number of forward calculations
    is bounded by that of the ordinary fit without its step halvings. Stop as soon as a model
    fits within the curve error; for this diagnostic no better fit is needed.
    """
    from scipy.optimize import isotonic_regression, lsq_linear

    nz = len(z)
    ceiling = np.log(VS_LIMIT / 1.02)
    m = np.minimum(isotonic_regression(np.log(vs)).x, ceiling)
    cumulative = np.tril(np.ones((nz, nz)))
    lower = np.r_[-np.inf, np.zeros(nz - 1)]
    budget = (iterations + 1) * (nz + 1)
    scale = 1 / (d * np.sqrt(len(d)))

    def predict(m):
        nonlocal budget
        budget -= 1
        return phase_velocity(z, np.exp(m), T, vp_vs=vp_vs)

    g = predict(m)
    if not np.all(g > 0):
        return np.nan, False
    rms = np.linalg.norm(scale * (d - g))
    while budget >= nz + 1:
        if rms <= error:
            return rms, False  # a satisfactory fit, even without convergence to a local minimum
        G = np.empty((len(T), nz))
        for j in range(nz):
            shift = m.copy()
            shift[j] += np.log(1.01)
            perturbed = predict(shift)
            if not np.all(perturbed > 0):
                return rms, False
            G[:, j] = scale * (perturbed - g) / 0.01
        A = np.vstack([G, DAMP * np.eye(nz)])
        b = np.r_[scale * (d - g), np.zeros(nz)] + A @ m
        fit = lsq_linear(A @ cumulative, b, bounds=(lower, np.inf), method="bvls")
        if not fit.success:
            return rms, False
        target = np.minimum(cumulative @ fit.x, ceiling)
        dm = target - m
        size = np.abs(dm).max()
        if size < CONVERGED:
            return rms, True
        dm *= min(1, MAX_STEP / size)
        for halving in range(min(MAX_HALVINGS + 1, budget)):
            trial = m + dm * 0.5**halving
            pred = predict(trial)
            if np.all(pred > 0):
                trial_rms = np.linalg.norm(scale * (d - pred))
                if trial_rms < rms:
                    m, g, rms = trial, pred, trial_rms
                    break
        else:
            # A local least-squares fit: a very small trial step fails to improve it.
            return rms, halving == MAX_HALVINGS and np.all(pred > 0)
    return rms, False


def low_velocity_evidence(T, d, z, vs, pred, iterations, error, log=print, vp_vs=0.0):
    """Log whether the average Rayleigh phase curve needs a decrease of Vs with depth: the fit of the starting model
    against that of a model whose Vs never decreases (Medwedeff et al. 2022, JGR Earth Surface 127, e2021JF006240;
    van Ginkel et al. 2025, The Cryosphere 19, 1469-1490, sect. 5.1).

    error: relative error of the curve.  A decrease is supported if the starting model fits within the error and the
    best non-decreasing model misses it by more than 1.5 times.  Both limits are conventions, checked on synthetic
    curves, not confidence bounds.  -> (the two misfits, the largest decrease of Vs, supported)."""
    from .dsurf_kernels import NoVelocity

    ordinary = float(np.sqrt(np.mean((pred / d - 1) ** 2)))
    decrease = 1 - vs / np.maximum.accumulate(vs)
    bottom = int(np.argmax(decrease))
    contrast = float(decrease[bottom])
    top = int(np.argmax(vs[: bottom + 1]))
    if contrast <= CONVERGED:
        log(
            "  low-velocity layer: none in the starting model (misfit %.2f %%, error of the average curve %.2f %%); "
            "the curve alone does not rule one out" % (100 * ordinary, 100 * error)
        )
        return ordinary, ordinary, contrast, False
    try:
        monotone, converged = monotonic_fit(T, d, z, vs, iterations, error, vp_vs)
    except (NoVelocity, ValueError, np.linalg.LinAlgError):  # the check must not stop the inversion
        monotone, converged = np.nan, False
    log(
        "  low-velocity layer: Vs of the starting model decreases by %.2g %% from %.4g to %.4g km; misfit %.2f %%, "
        "%.2f %% if Vs may not decrease; error of the average curve %.2f %%"
        % (100 * contrast, z[top], z[bottom], 100 * ordinary, 100 * monotone, 100 * error)
    )
    supported = bool(ordinary <= error and monotone > 1.5 * error and converged)
    if supported:
        log("  low-velocity layer: the data need a decrease of Vs; its depth, thickness and size remain uncertain")
        return ordinary, monotone, contrast, supported
    if monotone <= error:
        why = "a model without it fits within the error"
    elif ordinary > error:
        why = "the starting model does not fit within the error"
    elif not converged:
        why = "the fit without it did not converge"
    else:
        why = "the fit without it is hardly worse"
    log(
        "  low-velocity layer: NOT supported by the data alone: %s; compare starting models (inv.start_model_file, "
        "swant starts) or measure a wider band" % why
    )
    return ordinary, monotone, contrast, supported
