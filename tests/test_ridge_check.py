"""The warnings on an F-J reference that is off a clear ridge (swant.ridge_check)."""

import numpy as np

from swant import ridge_check

FREQS = np.round(np.geomspace(1, 5, 20), 3)
SCAN = np.arange(0.2, 3.0, 0.01)
RIDGE = 1.8 * FREQS**-0.5  # 1.8 to 0.8 km/s


def spectrum(curve=RIDGE, height=1.0):
    return np.asarray(height) * np.exp(-0.5 * ((SCAN - np.asarray(curve)[..., None]) / 0.04) ** 2)


def said(ref, velocity_range):
    lines = []
    ridge_check.report(ref, velocity_range, lines.append)
    return lines


def reference(c, image=None):
    return dict(freqs=FREQS, fj_c=SCAN, c=c, fj_image=spectrum() if image is None else image)


def test_silent_on_the_ridge():
    assert said(reference(RIDGE), (0.5, 2.0)) == []
    undefined = np.where(FREQS < 1.5, np.nan, RIDGE)
    assert said(reference(undefined), (0.5, 2.0)) == []


def test_upper_and_lower_limit_that_cut_the_ridge():
    c = np.minimum(RIDGE, 1.1)  # held at the limit where the ridge is above it
    lines = said(reference(c), (0.4, 1.2))
    hidden = FREQS[RIDGE > 1.2]
    assert "%.4g-%.4g Hz" % (hidden[0], hidden[-1]) in lines[0]
    assert "upper limit of data.velocity_range_kms (1.2 km/s)" in lines[0]
    lines = said(reference(np.maximum(RIDGE, 1.3)), (1.2, 2.0))
    assert "lower limit of data.velocity_range_kms (1.2 km/s)" in lines[0]


def test_no_limit_warning_for_a_ridge_that_stays_outside_or_with_the_reference_on_its_own_ridge():
    other = spectrum(np.full(len(FREQS), 2.5))  # a fast wave above the range, unconnected with the ridge inside
    both = np.maximum(other, spectrum(height=0.6))
    assert said(reference(RIDGE, both), (0.5, 2.0)) == []


def test_reference_through_an_empty_place():
    c = RIDGE.copy()
    c[8:13] *= 1.25
    (line,) = said(reference(c), (0.5, 2.0))
    assert "without a clear ridge at %.4g-%.4g Hz" % (FREQS[8], FREQS[12]) in line
    c = RIDGE.copy()
    c[8:10] *= 1.25  # two frequencies in a row: not told
    assert said(reference(c), (0.5, 2.0)) == []


def test_line_names_distance_and_band():
    x = np.arange(6) * 2.0
    c = np.tile(RIDGE, (6, 1))
    c[3:5, 5:9] *= 0.75
    ref = reference(RIDGE)
    ref["local"] = dict(position_km=x, freqs=FREQS, c=c, image=np.tile(spectrum(), (6, 1, 1)).astype(np.float32))
    (line,) = said(ref, (0.5, 2.0))
    assert "6-8 km at %.4g-%.4g Hz" % (FREQS[5], FREQS[8]) in line
    assert "%.1f %%" % (100 * 8 / 120) in line
