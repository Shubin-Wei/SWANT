"""What another program may hand over: the correlations C written by `swant export-sac`, turned into empirical Green's
functions, -dC/dt.

    python make_egf.py SAC_C OUT       OUT: a new folder, one SAC file per pair with the headers of the input
"""

import glob
import os
import sys

import numpy as np
from obspy.io.sac import SACTrace

source, out = sys.argv[1:]
os.makedirs(out, exist_ok=True)
files = sorted(glob.glob(os.path.join(source, "*.sac")))
for path in files:
    sac = SACTrace.read(path)
    n = len(sac.data)
    omega = 2j * np.pi * np.fft.rfftfreq(2 * n, sac.delta)
    sac.data = -np.fft.irfft(omega * np.fft.rfft(sac.data, 2 * n), 2 * n)[:n].astype(np.float32)
    sac.write(os.path.join(out, os.path.basename(path)))
print("%d files written to %s" % (len(files), out))
