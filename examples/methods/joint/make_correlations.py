"""Correlations of both waves for the quick array in the anisotropic model (scripts/model3d.py), as SAC files.

    python make_correlations.py OUT [--noise 0.02]

Writes OUT/ZZ, OUT/TT and OUT/RR (one file per station pair, two-sided, 20 Hz, positive lags from the station of evla,
evlo to that of stla, stlo) and OUT/stations.txt.  They are the correlations C of a diffuse field with Love and Rayleigh
waves of equal power (Aki 1957; Haney et al. 2012; docs/methods/5b_love_waves.md), with x = 2 pi f T, T the phase time of
the wave along the straight path (make_ccfs.pair_times), fundamental modes only:
    ZZ = J0(x_R)    TT = [J0 - J2](x_L) + [J0 + J2](x_R)    RR = [J0 - J2](x_R) + [J0 + J2](x_L)
plus noise of `noise` times the largest value of each component, independent from pair to pair.
"""

import argparse
import itertools
import os
import sys

import numpy as np
from obspy.io.sac import SACTrace
from scipy.special import jv

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import arrays  # noqa: E402
import make_ccfs  # noqa: E402
import modes  # noqa: E402

FS, MAXLAG, BAND = 20.0, 75.0, (0.25, 8.0)  # Hz, s, Hz


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--noise", type=float, default=0.02)
    a = ap.parse_args()
    xy, names = arrays.stations("quick")
    lon, lat = arrays.to_lonlat(xy)
    i, j = np.array(list(itertools.combinations(range(len(xy)), 2))).T
    n = int(2 * MAXLAG * FS)
    f = np.fft.rfftfreq(n, 1 / FS)
    taper = make_ccfs.taper_of(f, *BAND)
    use = taper > 0

    def argument(maps):
        return 2 * np.pi * f[use] * make_ccfs.pair_times(xy[i], xy[j], maps, f[use])[0][0]

    x_r, x_l = argument(dict(np.load(os.path.join(modes.HERE, "maps_3d.npz")))), argument(make_ccfs.love_maps(True))
    near_r, near_l = jv(0, x_r) + jv(2, x_r), jv(0, x_l) + jv(2, x_l)
    spectra = dict(ZZ=jv(0, x_r), TT=jv(0, x_l) - jv(2, x_l) + near_r, RR=jv(0, x_r) - jv(2, x_r) + near_l)
    rng = np.random.default_rng(3)
    for name, s in spectra.items():
        full = np.zeros((2, len(i), f.size), np.complex128)  # the waves and the noise
        full[0][:, use] = s * taper[use]
        full[1] = np.fft.rfft(rng.standard_normal((len(i), n)), axis=1) * taper
        wave, noise = np.roll(np.fft.irfft(full, n, axis=2), n // 2, axis=2)
        c = wave + a.noise * np.abs(wave).max() * noise / noise.std()
        c = np.c_[c, c[:, 0]]  # lags from -MAXLAG to MAXLAG
        os.makedirs(os.path.join(a.out, name), exist_ok=True)
        for k, (p, q) in enumerate(zip(i, j)):
            position = dict(evlo=lon[p], evla=lat[p], stlo=lon[q], stla=lat[q])
            sac = SACTrace(
                data=c[k].astype(np.float32), b=-MAXLAG, delta=1 / FS, kcmpnm=name, kstnm=names[q], **position
            )
            sac.write(os.path.join(a.out, name, "%s_%s.sac" % (names[p], names[q])))
    with open(os.path.join(a.out, "stations.txt"), "w") as fh:
        fh.write("network station longitude latitude elevation\n")
        fh.writelines("SY %s %.6f %.6f 0\n" % row for row in zip(names, lon, lat))
    print("written: %s (ZZ, TT, RR of %d pairs)" % (a.out, len(i)))


if __name__ == "__main__":
    main()
