"""The phase time of a station pair against the sum of its two legs through a station between them (swant disp).

For a station M between A and B, in cycles at the frequency f, with d the lengths of the paths and t = d / c:

    e = f [t_AB - (t_AM + t_MB) d_AB / (d_AM + d_MB)]

The factor takes the detour over M off (Lin et al. 2008, GJI 173, 281-298, eq. 8).  |e| >= 0.5 means a wrong number of
cycles in at least one of the three, or a velocity that changes strongly between the two paths.  M counts when it lies
within MAX_ANGLE of the line as seen from A and from B, the limit of Luo et al. (2015, GJI 201, 652-661); M is then at
most 0.009 d_AB off the line, inside the first Fresnel zone, half width sqrt(wavelength x d_AB) / 2 at the middle, of any
path shorter than 3000 wavelengths.  Of several stations M the median e is taken.

The percentage is not that of the wrong values.  Cycles that are wrong in proportion to the distance, as with a
reference off by a constant factor, cancel in part: with every value wrong the check gave 9-36 % in synthetic arrays.
Pairs without a station between them or with a leg that was not accepted (each leg needs disp.min_wavelengths) are not
checked, and can be wrong where the others are right.  Nothing measured is changed.
"""

import numpy as np

from .geo import geodesic_km
from .periods import by_period, told, told_band
from .signal import runs_of

MAX_ANGLE = 1.0  # degrees
MIN_PAIRS = 10  # checked pairs at a frequency, as swant.reference_check
# Convention, from 19 synthetic runs with known velocities: at 10 %, 189 of the 220 frequencies with 5 % or more of the
# values off by half a cycle gave a warning, and 11 of the other 348
WARN_PERCENT = 10.0
BLOCK = 2048  # stations or pairs handled at once
REFERENCE = (  # what to do about it, after a measurement
    "Look at the reference in figures/fj_reference.png: put it on the ridge (disp.fj_points, disp.fj_band_hz, or "
    "disp.reference), or leave these frequencies out (disp.fmin_hz, disp.fmax_hz)"
)
IMPORTED = "Look at how the imported velocities were measured, or leave these frequencies out (inv.band_hz)"
COLUMNS = "frequency_hz,values,checked,median_cycles,abs68_cycles,half_cycle_percent"


def legs(lon, lat, pairs):
    """Stations lon, lat (deg) and pairs [n, 2] of them -> [m, 3] rows of pairs: A-B, and the two legs A-M and M-B."""
    n = len(lon)
    pair = np.full((n, n), -1, np.int32)
    pair[pairs[:, 0], pairs[:, 1]] = pair[pairs[:, 1], pairs[:, 0]] = np.arange(len(pairs))
    azimuth = np.empty((n, n), np.float32)
    for k in range(0, n, BLOCK):
        azimuth[k : k + BLOCK] = geodesic_km(lon[k : k + BLOCK, None], lat[k : k + BLOCK, None], lon, lat)[1]
    out = [np.empty((0, 3), np.int32)]
    for k in range(0, len(pairs), BLOCK):
        a, b = pairs[k : k + BLOCK].T
        between = (pair[a] >= 0) & (pair[b] >= 0)
        for p, q in ((a, b), (b, a)):
            turn = azimuth[p] - azimuth[p, q][:, None]
            between &= np.abs((turn + 180) % 360 - 180) <= MAX_ANGLE
        row, m = np.nonzero(between)
        out.append(np.c_[row + k, pair[a[row], m], pair[b[row], m]].astype(np.int32))
    return np.concatenate(out)


def cycles_off(f, length, c, leg):
    """e of the pairs at one frequency (length km, c km/s; NaN: no value), the median over the stations between."""
    out = np.full(len(c), np.nan)
    ab, am, mb = leg[np.isfinite(c[leg]).all(axis=1)].T
    t = length / c
    e = f * (t[ab] - (t[am] + t[mb]) * length[ab] / (length[am] + length[mb]))
    order = np.lexsort((e, ab))
    pair, first, n = np.unique(ab[order], return_index=True, return_counts=True)
    e = e[order]
    out[pair] = (e[first + (n - 1) // 2] + e[first + n // 2]) / 2
    return out


def table(freqs, stations, length, c):
    """stations [pair, (lon1, lat1, lon2, lat2)] (deg), length (km, along the ground) and accepted c (NaN: none)
    [pair, frequency] -> array [frequency, COLUMNS]; the last three are NaN below MIN_PAIRS checked pairs."""
    use = np.isfinite(c).any(axis=1)
    length, c = np.broadcast_to(length, c.shape)[use], c[use]
    xy, index = np.unique(np.asarray(stations)[use].reshape(-1, 2), axis=0, return_inverse=True)
    leg = legs(xy[:, 0], xy[:, 1], index.reshape(-1, 2))
    rows = []
    for k, f in enumerate(freqs):
        e = cycles_off(f, length[:, k], c[:, k], leg)
        e = e[np.isfinite(e)]
        stats = (np.nan,) * 3
        if len(e) >= MIN_PAIRS:
            stats = np.median(e), np.percentile(np.abs(e), 68), 100 * np.mean(np.abs(e) >= 0.5)
        rows.append((f, np.isfinite(c[:, k]).sum(), len(e), *stats))
    return np.array(rows).reshape(-1, len(COLUMNS.split(",")))


def report(checks, say, advice=REFERENCE):
    """One log line, a warning where the legs disagree too often; nothing without a phase velocity."""
    f, values, checked, _, _, half = checks.T
    if not values.sum():
        return
    enough = np.isfinite(half)
    if not enough.any():
        say(
            "phase times against the sum of two legs: cannot be checked: at no frequency do %d pairs have a station "
            "within %g degree of the line between them and both legs accepted (each at least disp.min_wavelengths long). "
            "Nothing here tells whether the numbers of cycles are right" % (MIN_PAIRS, MAX_ANGLE)
        )
        return
    text = (
        "phase times against the sum of two legs through a station between: half a cycle or more off for %.1f %% of the "
        "%d accepted velocities that can be checked (%.0f %% of all)"
    )
    n = checked[enough].sum()
    text %= ((half * checked)[enough].sum() / n, n, 100 * n / values.sum())
    wrong = runs_of(enough & (half >= WARN_PERCENT))
    if not wrong:
        say(text + "; this does not find errors that cancel between the legs")
        return
    period = by_period(f)
    bands = ", ".join(told(f[a], period) if b - a == 1 else told_band(f[a], f[b - 1], period) for a, b in wrong)
    say(
        "WARNING: %s; %g %% or more at %s, where numbers of cycles are probably wrong, also of pairs that cannot be "
        "checked. %s; see data/two_leg_check.csv" % (text, WARN_PERCENT, bands, advice)
    )


def write_csv(path, checks):
    with open(path, "w") as fh:
        fh.write(COLUMNS + "\n")
        for f, values, checked, *stats in checks:
            stats = ["" if np.isnan(v) else fmt % v for v, fmt in zip(stats, ("%.3f", "%.3f", "%.2f"))]
            fh.write(",".join(["%.6f" % f, "%d" % values, "%d" % checked, *stats]) + "\n")


def of_rows(rows):
    """freqs, stations, length and c of table from the rows of a dispersion table (swant.read_dispersion)."""
    rows = [r for r in rows if r["c_kms"] is not None]
    if not rows:
        return np.empty(0), np.empty((0, 4)), np.empty((0, 0)), np.empty((0, 0))
    names = [(r["sta1"], r["sta2"]) for r in rows]
    pairs = {name: k for k, name in enumerate(dict.fromkeys(names))}
    q = [pairs[name] for name in names]
    periods, k = np.unique([r["period_s"] for r in rows], return_inverse=True)
    stations, length = np.empty((len(pairs), 4)), np.empty((len(pairs), 1))
    stations[q] = [(r["lon1"], r["lat1"], r["lon2"], r["lat2"]) for r in rows]
    length[q, 0] = [r["dist_km"] for r in rows]
    freqs, c = np.empty(len(periods)), np.full((len(pairs), len(periods)), np.nan)
    freqs[k] = [r["frequency_hz"] for r in rows]
    c[q, k] = [r["c_kms"] for r in rows]
    return freqs[::-1], stations, length, c[:, ::-1]
