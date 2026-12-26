#!/bin/bash
# The smoothing weight, the starting models and the checkerboard, on the quick example (docs/gallery/smoothing_weight.md,
# starting_models.md, checkerboard.md).
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick, after its run.sh (gets 5_lcurve,
#                                        5_starts and 5_checker_3km*); WORK: a new folder for two more inversions (about 0.3 GB)
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$1" && pwd) N=${3:-8}
W=$(mkdir -p "$2" && cd "$2" && pwd)
SET="python $HERE/../../scripts/set_config.py"

swant lcurve -c "$Q/config.yaml" --weights 0.02 0.05 0.15 0.5 1 2 --cores $N
for weight in 0.02 1; do                                              # far from the default 0.15 on either side
    mkdir -p "$W/weight_$weight"
    cp -r "$Q"/output/{1_clean,2_cc,3_disp} "$W/weight_$weight/"      # the same measurements
    cp "$Q/config.yaml" "$W/weight_$weight.yaml"
    $SET "$W/weight_$weight.yaml" output_dir="$W/weight_$weight" inv.weight=$weight cores=$N
    swant inv -c "$W/weight_$weight.yaml"
done
swant starts -c "$Q/config.yaml" --cores $N                           # three other starting models
swant checker -c "$Q/config.yaml" --size 3 --cores $N                 # travel times of rays
swant checker -c "$Q/config.yaml" --size 3 --waves --cores $N         # travel times of waves
python "$HERE/compare.py" "$Q/config.yaml" "$W/weight_0.02.yaml" "$W/weight_1.yaml"
