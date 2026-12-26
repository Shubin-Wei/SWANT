#!/bin/bash
# Averaging kernels of the model of the quick example (docs/gallery/averaging_kernels.md): what each value of the model
# is the average of.
#
#   bash run.sh QUICK [CORES]       QUICK: the work folder of examples/quick, after its run.sh; results: QUICK/output/5_resolution
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh QUICK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$1 N=${2:-8}

swant resolution -c "$Q/config.yaml" --cores $N
python "$HERE/plot.py" "$Q/config.yaml" "$Q/resolution.png"
