"""Is the F-J reference on a clear ridge of the spectrum it was picked from?  Two warnings (swant disp); nothing is changed.

  limits   the strongest ridge of the array's spectrum crosses a limit of data.velocity_range_kms: the spectrum is computed
           from half the lower to 1.5 x the upper limit (swant.reference.scan_velocities), the reference is picked inside;
  support  the spectrum near the reference is low: no ridge there, the picks were scattered and the smoothing went through.

The support is the largest value of the spectrum within NEAR of the reference over the largest of the same frequency.  LOW and
IN_A_ROW are conventions, set on synthetic arrays with a known answer: where the reference was within 5 % of the truth, 0.2 %
of the values fall below LOW at IN_A_ROW frequencies in a row; with the reference moved 20 or 30 % off on purpose, 84 %.
A reference on the clear ridge of another mode has support: neither warning finds it.
"""

import numpy as np
from scipy.ndimage import label

from .periods import by_period, told_band
from .signal import runs_of

NEAR = 0.05  # half of the default disp.reference_error
LOW = 0.4
IN_A_ROW = 3
STEP = 0.1  # the largest relative step of one ridge between neighbouring frequencies (4-10 % apart)
LARGEST = 3  # areas of a line named in the log


def support(image, c_scan, c, inside):
    """Largest value within NEAR of the curves c [..., frequency] over the largest of each frequency at the velocities
    `inside` -> [..., frequency]; image [..., frequency, velocity]."""
    near = np.abs(c_scan / c[..., None] - 1) <= NEAR
    return np.where(near, image, 0).max(axis=-1) / np.maximum(image[..., inside].max(axis=-1), 1e-300)


def unsupported(image, c_scan, c, velocity_range):
    """True where the support is below LOW at IN_A_ROW frequencies in a row or more -> [..., frequency]."""
    inside = (c_scan >= velocity_range[0]) & (c_scan <= velocity_range[1])
    low = support(image, c_scan, c, inside) < LOW
    out = np.zeros_like(low)
    for index in np.ndindex(low.shape[:-1]):
        for a, b in runs_of(low[index]):
            out[index][a:b] = b - a >= IN_A_ROW
    return out


def cut_ridges(image, c_scan, freqs, c, velocity_range):
    """Bands where the strongest ridge is beyond a velocity limit, goes on inside the range, and the reference c has no
    support against it -> [(first frequency, last frequency, median velocity of the ridge, 0: lower or 1: upper limit)]."""
    lo, hi = velocity_range
    j = image.argmax(axis=1)
    v = np.where((j > 0) & (j < len(c_scan) - 1), c_scan[j], np.nan)  # a maximum on the edge of the scan is no ridge
    low = support(image, c_scan, c, slice(None)) < LOW
    with np.errstate(invalid="ignore"):
        joined = np.r_[False, np.abs(np.log(v[1:] / v[:-1])) <= STEP, False]  # to the frequency before
        beyond = v < lo, v > hi
    out = []
    for side, mask in enumerate(beyond):
        for start, end in runs_of(mask):
            breaks = [start, *(k for k in range(start + 1, end) if not joined[k]), end]
            for a, b in zip(breaks[:-1], breaks[1:]):
                goes_on = (joined[a] and not mask[a - 1]) or (joined[b] and not mask[b])
                if b - a >= IN_A_ROW and goes_on and np.median(low[a:b]):
                    out.append((freqs[a], freqs[b - 1], float(np.median(v[a:b])), side))
    return out


def report(ref, velocity_range, say):
    """The warnings on the reference ref (swant.reference.build) of an F-J spectrum."""
    velocity_range = [float(v) for v in velocity_range]
    freqs, c_scan = ref["freqs"], ref["fj_c"]
    period = by_period(freqs)
    defined = np.flatnonzero(np.isfinite(ref["c"]))
    image, f, c = ref["fj_image"][defined], freqs[defined], ref["c"][defined]
    for f0, f1, v, side in cut_ridges(image, c_scan, f, c, velocity_range):
        say(
            "WARNING: at %s the strongest ridge of the F-J spectrum is near %.3g km/s, beyond the %s limit of "
            "data.velocity_range_kms (%g km/s), and the reference cannot follow it. If it is the fundamental mode, move that "
            "limit past the ridge and run `swant disp` again (figures/fj_reference.png)"
            % (told_band(f0, f1, period), v, ("lower", "upper")[side], velocity_range[side])
        )
    local = ref.get("local", {})
    if "position_km" in local:
        _report_line(local, c_scan, velocity_range, period, say)
        return
    bands = [told_band(f[a], f[b - 1], period) for a, b in runs_of(unsupported(image, c_scan, c, velocity_range))]
    if bands:
        say(
            "WARNING: the reference goes through places of the F-J spectrum without a clear ridge at %s: nothing supports it, or "
            "the number of cycles, there. Limit disp.fj_band_hz to the clear ridge, or give points on it (disp.fj_points)"
            % ", ".join(bands)
        )


def _report_line(local, c_scan, velocity_range, period, say):
    """The support of the local references of a line: the areas along the line and in frequency without it."""
    f, x = local["freqs"], local["position_km"]
    low = unsupported(local["image"], c_scan, local["c"], velocity_range)
    areas, n = label(low)
    if not n:
        return
    size = np.bincount(areas.ravel())[1:]
    named = []
    for i in np.argsort(-size, kind="stable")[:LARGEST]:
        node, k = np.nonzero(areas == i + 1)
        first, last = x[node.min()], x[node.max()]
        where = "%.3g km" % first if first == last else "%.3g-%.3g km" % (first, last)
        named.append("%s at %s" % (where, told_band(f[k.min()], f[k.max()], period)))
    say(
        "WARNING: the local references go through places without a clear ridge in %.1f %% of the nodes and frequencies; the "
        "largest areas, by the distance of figures/fj_reference_local.png: %s. Nothing supports the reference, or the number "
        "of cycles, there: limit disp.fj_band_hz to the clear ridges, and do not rely on results that rest on these areas"
        % (100 * low.mean(), "; ".join(named))
    )
