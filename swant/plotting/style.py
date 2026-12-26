"""Whether a figure shows periods or frequencies, and the text and ticks that go with it."""

import numpy as np

PERIOD_HZ = 1.0  # figures of bands whose middle is below this show periods


def by_period(f):
    """Whether values at the frequencies f (Hz; or the ends of a band) are drawn against period: when the middle of the band
    (on a logarithmic axis) is below 1 Hz.  Long-period (regional) surface waves are described by their period, those of
    local arrays by their frequency."""
    return bool(np.sqrt(np.min(f) * np.max(f)) < PERIOD_HZ)


def abscissa(f):
    """The frequencies f (Hz) as the x values of axes.band_axis: periods (s) when by_period."""
    f = np.asarray(f, float)
    return 1 / f if by_period(f) else f


def band_text(lo, hi, period):
    """A band lo-hi (Hz) for titles: "5\u201310 s" (period) or "1\u20132 Hz (0.5\u20131 s)"."""
    t = "%g\u2013%g s" % (float("%.2g" % (1 / hi)), float("%.2g" % (1 / lo)))
    return t if period else "%g\u2013%g Hz (%s)" % (float("%.3g" % lo), float("%.3g" % hi), t)


def nice_log_ticks(lo, hi):
    """1, 2, 5 x 10^n within [lo, hi]; 1-9 x 10^n when that leaves fewer than three."""
    for subs in ((1, 2, 5), range(1, 10)):
        t = [m * 10.0**e for e in range(int(np.floor(np.log10(lo))) - 1, int(np.ceil(np.log10(hi))) + 1) for m in subs]
        t = [v for v in t if lo * 0.999 <= v <= hi * 1.001]
        if len(t) >= 3:
            return t
    return t
