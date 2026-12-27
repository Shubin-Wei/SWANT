"""Frequencies as they are told in the figures and the messages: long-period (regional) surface waves are described by their
period, those of local arrays by their frequency."""

import numpy as np

PERIOD_HZ = 1.0  # bands whose middle is below this are told by period


def by_period(f):
    """Whether values at the frequencies f (Hz; or the ends of a band) are told by period: when the middle of the band (on
    a logarithmic axis) is below 1 Hz."""
    return bool(np.sqrt(np.min(f) * np.max(f)) < PERIOD_HZ)


def told(f, period):
    """One frequency (Hz) or several in a message: "5 s (0.2 Hz)" with period, else "2 Hz".  The frequency always stays:
    the settings are frequencies."""
    f = np.atleast_1d(f)
    hz = ", ".join("%.4g" % v for v in f) + " Hz"
    return "%s s (%s)" % (", ".join("%.3g" % (1 / v) for v in f), hz) if period else hz


def told_band(lo, hi, period):
    """A band lo-hi (Hz) in a message: "2-5 s (0.2-0.5 Hz)" with period, else "1-2 Hz"."""
    hz = "%.4g-%.4g Hz" % (lo, hi)
    return "%.3g-%.3g s (%s)" % (1 / hi, 1 / lo, hz) if period else hz
