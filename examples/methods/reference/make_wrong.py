"""A reference curve that is wrong in one band: that of swant disp, FAST too fast around CENTRE.

python make_wrong.py reference.csv OUT.txt       OUT.txt: frequency_Hz c_km/s, as disp.reference_file takes it
"""

import sys

import numpy as np

CENTRE, WIDTH, FAST = 1.2, 0.25, 0.20  # Hz, in ln f, share of c

table = np.genfromtxt(sys.argv[1], delimiter=",", names=True, skip_header=1)
f, c = table["frequency_hz"], table["c_ref_kms"]
c = c * (1 + FAST * np.exp(-0.5 * (np.log(f / CENTRE) / WIDTH) ** 2))
np.savetxt(sys.argv[2], np.c_[f, c], "%.6f", header="frequency_Hz c_km/s")
print("written: %s" % sys.argv[2])
