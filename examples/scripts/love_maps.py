"""Phase and group velocity maps of the fundamental Love wave of the 3-D model (model3d.py), isotropic and with its
two areas of radial anisotropy, computed with disba (Luu 2021; pip install disba) on every column and kept as
maps_love.npz so that the records of the love and joint examples can be made without it.

    python love_maps.py [--cores 8]      -> maps_love.npz

maps_love.npz: x (km, the grid in x and in y, 0.2 km apart), freqs (Hz), isotropic and anisotropic [c or U, freq, ix,
iy] (km/s), background [c or U, freq] of the column without structures.
"""

import argparse
import os
import time
from multiprocessing import Pool

import mode_maps
import model3d as D
import numpy as np
from disba import GroupDispersion, PhaseDispersion

FREQS = D.FREQS[D.FREQS > 0.13]


def velocities(layers):
    h, vp, vs, rho = layers.T.copy()
    out = [
        d(h, vp, vs, rho, dc=0.001)(1 / FREQS[::-1], mode=0, wave="love") for d in (PhaseDispersion, GroupDispersion)
    ]
    return np.array([v.velocity[::-1] for v in out])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cores", type=int, default=os.cpu_count())
    t0, n = time.time(), ap.parse_args().cores
    x = np.arange(-mode_maps.GRID_L, mode_maps.GRID_L + mode_maps.GRID_DX / 2, mode_maps.GRID_DX)
    out = dict(x=x, freqs=FREQS, background=velocities(D.column_layers(25.0, -25.0)))
    with Pool(n) as pool:
        for name, layers in (("isotropic", D.column_layers), ("anisotropic", D.love_layers)):
            cols = [layers(p, q) for p in x for q in x]
            uniq = {c.tobytes(): c for c in cols}
            res = dict(zip(uniq, pool.map(velocities, list(uniq.values()), chunksize=8)))
            v = np.stack([res[c.tobytes()] for c in cols], axis=-1).reshape(2, FREQS.size, x.size, x.size)
            out[name] = v.astype(np.float32)
    path = os.path.join(D.M.HERE, "maps_love.npz")
    np.savez_compressed(path, **out)
    print("written %s (%.0f s)" % (path, time.time() - t0))


if __name__ == "__main__":
    main()
