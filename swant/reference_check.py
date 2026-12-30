"""The reference curve checked against the measured group velocities (swant disp).

The phase slowness follows from the group slowness by integration from an anchor frequency f_a (Bensen et al. 2007,
eq. 8):  f s_c(f) = f_a s_c(f_a) + integral of s_u df.  s_u is at every frequency the median over the pairs of their
measured group slowness, taken as the difference from the pair's reference: the pairs measured change with frequency,
and where each has its own reference (disp.fj_window_wavelengths, 3-D models) the differences between the pairs stay
out of the integral.  The anchor is the lowest frequency with enough pairs, where one cycle more or less changes the
velocity most and a wrong count is least likely; s_c(f_a) is the median measured there.  The group velocities hold no
information on s_c(f_a) (Boschi et al. 2013, section 3.1): a reference that has put the measured phase velocities on
its own wrong cycle, f / c off by a constant, is not found; one with a wrong shape is.

Limit of the difference: the error of a single pair, half the 16-84 % range of the pairs, is carried through the same
integral as if it had the same sign at every frequency, the upper bound of the propagated error.  Beyond it the
reference is off by more than the pairs differ from each other.  The cycle count allows for an error of the reference
of disp.reference_error (swant.dispersion, step 5), and a pair can be off it by the difference and the limit together:
the warning is given where the difference is beyond the limit and the two together are beyond disp.reference_error.
Nothing measured is changed.
"""

import numpy as np
from scipy.integrate import cumulative_trapezoid

from .periods import by_period, told, told_band
from .reference import group_velocity
from .signal import runs_of

MIN_PAIRS = 10  # at each frequency, as for the median deviation of median_vs_reference.csv
LARGEST = 3  # pairs named in the log
COLUMNS = ("frequency_hz", "c_ref_kms", "c_from_group_kms", "median_c_kms", "difference_percent", "limit_percent")


def _median_and_error(x, ok):
    """Median over the accepted pairs and half their 16-84 % range, per frequency; NaN below MIN_PAIRS."""
    out = np.full((2, x.shape[1]), np.nan)
    for k in np.flatnonzero(ok.sum(axis=0) >= MIN_PAIRS):
        lo, mid, hi = np.percentile(x[ok[:, k], k], [16, 50, 84])
        out[:, k] = mid, 0.5 * (hi - lo)
    return out


def compare(freqs, c_ref, u_ref, c, ok, u, ok_u):
    """c, u [pair, frequency] with their accepted values ok, ok_u, against the reference c_ref, u_ref [frequency], or
    [pair, frequency] with one per pair -> array [frequency, COLUMNS] from the anchor up, at the frequencies with
    enough group velocities (linear in f across a gap: a wrong reference can lose the arrivals there); no rows when
    there are fewer than two.  With one reference per pair, c_ref_kms is their median."""
    dc, dc_err = _median_and_error(1 / c - 1 / c_ref, ok)
    du, du_err = _median_and_error(1 / u - 1 / u_ref, ok_u)
    use = np.flatnonzero(np.isfinite(du))
    use = use[np.cumsum(np.isfinite(dc[use])) > 0]  # from the first frequency with enough phase velocities too
    if len(use) < 2:
        return np.empty((0, len(COLUMNS)))
    c_all = np.median(np.atleast_2d(c_ref), axis=0)
    su = du + 1 / group_velocity(freqs, c_all)  # with one reference: the median measured group slowness
    f, a, s_ref = freqs[use], use[0], 1 / c_all[use]
    s = (f[0] * (s_ref[0] + dc[a]) + cumulative_trapezoid(su[use], f, initial=0)) / f
    err = (f[0] * dc_err[a] + cumulative_trapezoid(du_err[use], f, initial=0)) / f
    return np.c_[f, 1 / s_ref, 1 / s, 1 / (s_ref + dc[use]), 100 * (s / s_ref - 1), 100 * err / s]


def report(table, reference_error, say):
    """One log line, or a warning with the frequencies where the reference is off too far (see above)."""
    if not len(table):
        say("reference not checked against the group velocities: too few pairs with both velocities")
        return
    f, _, _, _, diff, limit = table.T
    allowed = np.maximum(limit, 100 * reference_error - limit)
    k = int(np.argmax(np.abs(diff) / allowed))
    text = "reference against the measured group velocities, integrated from %s: %+.1f %% at %s (allowed %.1f %%)"
    period = by_period(f)
    text %= (told(f[0], period), diff[k], told(f[k], period), allowed[k])
    beyond = runs_of(np.abs(diff) > allowed)
    if beyond:
        bands = (told(f[a], period) if b - a == 1 else told_band(f[a], f[b - 1], period) for a, b in beyond)
        say(
            "WARNING: %s; more than allowed at %s, where the reference may be on another mode or off the ridge: "
            "see data/reference_check.csv and figures/fj_reference.png" % (text, ", ".join(bands))
        )
    else:
        say(text)


def report_phase_scatter(c_ref, c, ok, reference_error, say):
    """Robust spread of the accepted phase-velocity deviations from each pair's reference, per frequency."""
    ref = np.broadcast_to(c_ref, c.shape)
    spreads = []
    for k in range(c.shape[1]):
        use = ok[:, k] & np.isfinite(ref[:, k])
        if use.any():
            dev = 100 * (c[use, k] / ref[use, k] - 1)
            spreads.append(1.4826 * np.median(np.abs(dev - np.median(dev))))
    values = (
        "median %.2f %%, maximum %.2f %%" % (np.median(spreads), max(spreads))
        if spreads
        else "no accepted values with a reference"
    )
    say(
        "accepted phase velocities against their reference, scatter per frequency (1.4826 MAD): %s; "
        "disp.reference_error = %.2f %% (accepted values have already been screened using this setting, "
        "so the scatter is biased low)" % (values, 100 * reference_error)
    )


def cycles_off(freqs, c_ref, c, ok, length):
    """Cycles between the phase of every accepted velocity and its reference, f length (1 / c - 1 / c_ref), positive
    where the pair is slower -> [pair, frequency], NaN where not accepted.  length: the distance (km), [pair, 1], or
    [pair, frequency] along the ground."""
    return np.where(ok, freqs * length * (1 / c - 1 / c_ref), np.nan)


def report_cycles(freqs, off, sta1, sta2, say):
    """One log line on cycles_off, and nothing without a phase velocity.  The number of cycles is set by the reference
    at the first frequency of a curve only (swant.dispersion, step 5): further up the curve may leave it by any amount,
    with a wrong number of cycles or with the structure: in a synthetic areal array most pairs a cycle off were right."""
    pairs = np.flatnonzero(np.isfinite(off).any(axis=1))
    if not len(pairs):
        return
    at = np.nanargmax(np.abs(off[pairs]), axis=1)
    most = off[pairs, at]
    first = np.argsort(-np.abs(most))[:LARGEST]
    say(
        "phase velocities against the reference of the pair, in cycles (frequency x distance x (1/c - 1/c_ref)): %d of %d "
        "pairs reach half a cycle or more, %d a whole cycle or more (another structure along the path, or a wrong number of "
        "cycles); largest: %s"
        % (
            (np.abs(most) >= 0.5).sum(),
            len(pairs),
            (np.abs(most) >= 1).sum(),
            ", ".join(
                "%s-%s %+.2f at %s" % (sta1[pairs[i]], sta2[pairs[i]], most[i], told(freqs[at[i]], by_period(freqs)))
                for i in first
            ),
        )
    )


def write_csv(path, table):
    np.savetxt(path, table, fmt="%.6f,%.5f,%.5f,%.5f,%.2f,%.2f", header=",".join(COLUMNS), comments="")
