"""Correlations given by their spectra, written as SAC files: the input of the examples that do not start from records.

One file per pair of the quick array and component, two-sided, 20 Hz, positive lags from the station of evla, evlo to
that of stla, stlo, and the station table OUT/stations.txt.
"""

import itertools
import os

import arrays
import make_ccfs
import numpy as np
from obspy.io.sac import SACTrace

FS, MAXLAG, BAND = 20.0, 75.0, (0.25, 8.0)  # Hz, s, Hz
N = int(2 * MAXLAG * FS)
F = np.fft.rfftfreq(N, 1 / FS)
TAPER = make_ccfs.taper_of(F, *BAND)
USE = TAPER > 0  # the frequencies at which the spectra are given


def pairs():
    """The stations of the quick array and all their pairs -> (xy [n, 2] km, names, i, j)."""
    xy, names = arrays.stations("quick")
    i, j = np.array(list(itertools.combinations(range(len(xy)), 2))).T
    return xy, names, i, j


def write(out, spectra, noise):
    """spectra {component: [pair, F[USE]]} -> OUT/<component>/<station>_<station>.sac.  Each component gets noise, of its
    band, `noise` times its largest value, independent from pair to pair."""
    xy, names, i, j = pairs()
    lon, lat = arrays.to_lonlat(xy)
    rng = np.random.default_rng(3)
    for name, s in spectra.items():
        full = np.zeros((2, len(i), F.size), np.complex128)  # the waves and the noise
        full[0][:, USE] = s * TAPER[USE]
        full[1] = np.fft.rfft(rng.standard_normal((len(i), N)), axis=1) * TAPER
        wave, random = np.roll(np.fft.irfft(full, N, axis=2), N // 2, axis=2)
        c = wave + noise * np.abs(wave).max() * random / random.std()
        c = np.c_[c, c[:, 0]]  # lags from -MAXLAG to MAXLAG
        os.makedirs(os.path.join(out, name), exist_ok=True)
        for k, (p, q) in enumerate(zip(i, j)):
            position = dict(evlo=lon[p], evla=lat[p], stlo=lon[q], stla=lat[q])
            sac = SACTrace(
                data=c[k].astype(np.float32), b=-MAXLAG, delta=1 / FS, kcmpnm=name, kstnm=names[q], **position
            )
            sac.write(os.path.join(out, name, "%s_%s.sac" % (names[p], names[q])))
    with open(os.path.join(out, "stations.txt"), "w") as fh:
        fh.write("network station longitude latitude elevation\n")
        fh.writelines("SY %s %.6f %.6f 0\n" % row for row in zip(names, lon, lat))
    print("written: %s (%s of %d pairs)" % (out, ", ".join(spectra), len(i)))
