#!/bin/bash
# Quick example: one day of noise records of 36 stations -> correlations -> phase velocities -> 3-D Vs model, and a
# figure against the true model (docs/examples/quick.md).  The commands can also be typed one at a
# time, with W and N set by hand.
#
#   bash run.sh WORK [CORES]       WORK: a new folder for the data and results (about 0.3 GB); CORES: default 8
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh WORK [CORES]   (WORK: a new folder for the data and results)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
W=$1 N=${2:-8}

python "$HERE/../scripts/make_quick.py" "$W" --cores $N                        # W/raw, W/stations.txt
swant init -o "$W/config.yaml" --raw "$W/raw" --stations "$W/stations.txt" --out "$W/output" --velocity 0.8 3.4
python "$HERE/../scripts/set_config.py" "$W/config.yaml" cores=$N plots.relief=null    # no terrain: invented place
swant clean -c "$W/config.yaml"                                                # figures: W/output/1_clean/figures
swant cc -c "$W/config.yaml"                                                   # W/output/2_cc/figures
swant disp -c "$W/config.yaml"                                                 # W/output/3_disp/figures
swant inv -c "$W/config.yaml"                                                  # W/output/4_inv/figures
python "$HERE/plot.py" "$W/config.yaml" "$W/quick.png"
