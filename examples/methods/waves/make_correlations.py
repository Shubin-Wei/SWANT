"""Correlations of the quick array over ground with two small slow bodies, from the times of waves, as SAC files.

    python make_correlations.py OUT [--cores 8] [--noise 0.02]

The ground is the layered model of scripts/models.txt with two round bodies, Vs lower by SLOWER down to BOTTOM (BODIES).
At every frequency the phase velocities of the columns inside and outside the bodies make a map; the wave equation on
that map (swant/inversion/waves.py, docs/methods/6_inversion.md) gives the time T of the wave between two stations, which
bends and heals behind the bodies.  The correlation is that of a diffuse field, J0(2 pi f T) (Aki 1957), plus noise.
Writes OUT/ZZ, OUT/stations.txt (scripts/sac_correlations.py) and OUT/times.csv: the median ratio of the delay of the
wave to that of the ray for the paths through the middle of each body.
"""

import argparse
import os
import sys

import numba
import numpy as np
from scipy.special import j0

from swant import api
from swant.inversion import waves
from swant.inversion.dsurf_bspline import gridder

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import model3d  # noqa: E402
import sac_correlations as sac  # noqa: E402

BODIES = ((-2.2, 1.8, 1.5), (2.2, -1.8, 3.0))  # centre east, north and diameter (km)
SLOWER, BOTTOM, EDGE = 0.15, 0.8, 0.2  # share of Vs, km, km: the width of the rim
FREQS = np.geomspace(0.35, 3.0, 24)  # Hz
STEP, HALF, EARTH = 0.1, 8.0, 6371.0  # km: node spacing and half the side of the maps


def inside(x, y):
    """1 in the bodies, 0 outside, linear over the rim."""
    return np.max([np.clip(0.5 + (0.5 * d - np.hypot(x - a, y - b)) / EDGE, 0, 1) for a, b, d in BODIES], axis=0)


def vs_percent(x, y, z):
    """The true Vs perturbation (%)."""
    return -100 * SLOWER * inside(x, y) * (z <= BOTTOM)


def velocities():
    """Phase velocities at FREQS (km/s) outside and inside the bodies."""
    z = np.r_[np.arange(0, 2.4, 0.1), 2.4, 3, 4, 6, 10]
    z = np.unique(np.r_[z, BOTTOM + 1e-3])
    vs = model3d.background(z)
    return [api.phase_velocity(z, vs * (1 - share * (z <= BOTTOM)), 1 / FREQS) for share in (0, SLOWER)]


def times(xy, i, j, cores):
    """Times of the waves and of the rays [frequency, pair] (s), on the plane that touches the earth at the equator."""
    n = int(round(2 * HALF / STEP)) + 3  # nodes of the map, one more on every side
    d = STEP / EARTH
    axis = (np.arange(n) - (n - 1) / 2) * STEP
    east, south = np.meshgrid(axis, axis, indexing="ij")  # waves.py takes maps as [longitude, colatitude]
    share = inside(east, -south)
    first = np.pi / 2 - (HALF / EARTH)
    grid = (first, first, d, d)
    place = np.c_[np.pi / 2 - xy[:, 1] / EARTH, np.pi / 2 + xy[:, 0] / EARTH]
    outer, inner = velocities()
    tasks = []
    for f, c0, c1 in zip(FREQS, outer, inner):
        c = 1 / (1 / c0 + share * (1 / c1 - 1 / c0))
        tasks.append((c, gridder(np.float64, c, 2, 2), 1 / f, place[i], place[j], None))
    t = np.array([t for t, _ in waves.phase_times(tasks, grid, EARTH, (2, 8, 8), cores, derivatives=False)])
    rays = [waves.first_arrivals(c, fine, place, *grid, EARTH, 2, 8, 8)[1][i, j] for c, fine, *_ in tasks]
    return t, np.array(rays), outer


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--cores", type=int, default=8)
    ap.add_argument("--noise", type=float, default=0.02)
    a = ap.parse_args()
    numba.set_num_threads(a.cores)
    xy, _, i, j = sac.pairs()
    distance = np.hypot(*(xy[i] - xy[j]).T)
    t, rays, c = times(xy, i, j, a.cores)
    late, late_ray = (v * c[:, None] / distance - 1 for v in (t, rays))  # relative to the ground without bodies
    f = sac.F[sac.USE]
    path = np.array([np.interp(np.log(f), np.log(FREQS), v) for v in late.T])  # smooth between the frequencies
    sac.write(a.out, dict(ZZ=j0(2 * np.pi * f * distance[:, None] / np.interp(f, FREQS, c) * (1 + path))), a.noise)

    along = xy[j] - xy[i]
    rows = []
    for x0, y0, size in BODIES:
        to = np.array([x0, y0]) - xy[i]
        share = np.sum(to * along, axis=1) / distance**2  # where the path passes the centre
        beside = np.abs(to[:, 0] * along[:, 1] - to[:, 1] * along[:, 0]) / distance
        use = (share > 0.2) & (share < 0.8) & (beside < 0.15 * size)
        for k, freq in enumerate(FREQS):
            rows.append((size, freq, c[k] / freq, use.sum(), np.median(late[k, use] / late_ray[k, use])))
    head = "diameter_km,frequency_hz,wavelength_km,paths,delay_of_wave_over_ray"
    np.savetxt(os.path.join(a.out, "times.csv"), rows, "%.4g", ",", header=head, comments="")


if __name__ == "__main__":
    main()
