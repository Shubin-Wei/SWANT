"""Correlations of the quick array in noise that comes mostly from one side, as SAC files.

    python make_correlations.py OUT [--noise 0.02]

The model is that of the quick example.  Distant sources whose energy depends on the azimuth theta they are at,

    E = FLOOR + exp(-(theta - LOUDEST)^2 / (2 SECTOR^2)),

give two stations, the second at azimuth phi from the first, the correlation spectrum (docs/methods/5_dispersion.md)

    C(f) = mean over theta of E(theta) exp(i 2 pi f T cos(theta - phi)) ,

T the phase time along the straight path (make_ccfs.pair_times).  With E the same everywhere it is J0(2 pi f T).  Noise
of `noise` times the largest correlation is added.  Writes OUT/ZZ and OUT/stations.txt (scripts/sac_correlations.py).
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

LOUDEST, SECTOR, FLOOR = 240.0, 25.0, 0.2  # degrees, degrees, share of the largest energy
ORDERS = 12  # harmonics of E: the next is below 1e-6 of the mean


def energy(azimuth):
    """E at azimuths (degrees) the noise comes from."""
    off = (azimuth - LOUDEST + 180) % 360 - 180
    return FLOOR + np.exp(-0.5 * (off / SECTOR) ** 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--noise", type=float, default=0.02)
    a = ap.parse_args()
    xy, _, i, j = sac.pairs()
    f = sac.F[sac.USE]
    maps = dict(np.load(os.path.join(modes.HERE, "maps_3d.npz")))
    phase = 2 * np.pi * f * make_ccfs.pair_times(xy[i], xy[j], maps, f)[0][0]
    phi = np.arctan2(*(xy[j] - xy[i]).T)[:, None]
    theta = np.radians(np.arange(0.0, 360.0))
    e = energy(np.degrees(theta)) / energy(np.degrees(theta)).mean()
    spectra = np.zeros(phase.shape, np.complex128)
    for n in range(ORDERS):  # exp(i x cos(theta - phi)) = sum over n of i^n J_n(x) exp(i n (theta - phi))
        harmonic = np.mean(e * np.exp(1j * n * theta))
        spectra += (1 if n == 0 else 2) * 1j**n * jv(n, phase) * (harmonic * np.exp(-1j * n * phi)).real
    sac.write(a.out, dict(ZZ=spectra), a.noise)


if __name__ == "__main__":
    main()
