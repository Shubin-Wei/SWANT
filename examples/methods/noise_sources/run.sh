#!/bin/bash
# A strong source of noise inside the array: finding it, and what it does to the phase velocities
# (docs/examples/noise_sources.md).  The records are those of the quick example with one more source that never stops.
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick; WORK: a new folder (about 0.3 GB)
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$1 W=$2 N=${3:-8}
SOURCE="1.5 -2.0 0.2"               # km east and north of the centre, share of the energy of the records

python "$HERE/../../scripts/make_quick.py" "$W" --cores $N --local-source $SOURCE
swant init -o "$W/config.yaml" --raw "$W/raw" --stations "$W/stations.txt" --out "$W/output" --velocity 0.8 3.4
python "$HERE/../../scripts/set_config.py" "$W/config.yaml" cores=$N plots.relief=null
swant clean -c "$W/config.yaml"
swant cc -c "$W/config.yaml"
swant disp -c "$W/config.yaml"
swant sources -c "$W/config.yaml"                                              # figure: 5_sources/figures/sources.png
python "$HERE/plot.py" "$Q/config.yaml" "$W/config.yaml" "$W/noise_sources.png" $SOURCE
