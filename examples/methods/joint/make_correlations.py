"""Correlations of both waves for the quick array in the anisotropic model (scripts/model3d.py), as SAC files.

    python make_correlations.py OUT [--noise 0.02]

Writes OUT/ZZ, OUT/TT, OUT/RR and OUT/stations.txt (scripts/sac_correlations.py).  They are the correlations C of a
diffuse field with Love and Rayleigh waves of equal power (Aki 1957; Haney et al. 2012;
docs/methods/5b_love_waves.md), with x = 2 pi f T, T the phase time of the wave along the straight path
(make_ccfs.pair_times), fundamental modes only:
    ZZ = J0(x_R)    TT = [J0 - J2](x_L) + [J0 + J2](x_R)    RR = [J0 - J2](x_R) + [J0 + J2](x_L)
plus noise of `noise` times the largest value of each component, independent from pair to pair.
"""

import argparse
import os
import sys

import numpy as np
from scipy.special import jv

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import make_ccfs  # noqa: E402
import modes  # noqa: E402
import sac_correlations as sac  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--noise", type=float, default=0.02)
    a = ap.parse_args()
    xy, _, i, j = sac.pairs()
    f = sac.F[sac.USE]

    def argument(maps):
        return 2 * np.pi * f * make_ccfs.pair_times(xy[i], xy[j], maps, f)[0][0]

    x_r, x_l = argument(dict(np.load(os.path.join(modes.HERE, "maps_3d.npz")))), argument(make_ccfs.love_maps(True))
    near_r, near_l = jv(0, x_r) + jv(2, x_r), jv(0, x_l) + jv(2, x_l)
    spectra = dict(ZZ=jv(0, x_r), TT=jv(0, x_l) - jv(2, x_l) + near_r, RR=jv(0, x_r) - jv(2, x_r) + near_l)
    sac.write(a.out, spectra, a.noise)


if __name__ == "__main__":
    main()
