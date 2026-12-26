"""The Vs model of the quick example against the true one.

python compare.py CONFIG
"""

import os
import sys

from swant import api

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import truth  # noqa: E402

print("recovered against true Vs perturbation (nodes with data): depth_km, correlation, slope")
truth.print_rows(truth.recovery(api.load_config(sys.argv[1]))[-1])
