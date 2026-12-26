#!/bin/bash
# The reference curve: how a wrong one shows, and a model as the reference, on the quick example
# (docs/gallery/reference_curve.md).
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick, after its run.sh; WORK: a new folder
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$1" && pwd) N=${3:-8}
W=$(mkdir -p "$2" && cd "$2" && pwd)

python "$HERE/make_wrong.py" "$Q/output/3_disp/data/reference.csv" "$W/wrong.txt"       # a curve picked badly
cp "$Q/output/4_inv/data/start_model.csv" "$W/model.csv"                                # the 1-D model of a first inversion
for name in wrong model; do
    mkdir -p "$W/$name"
    cp -r "$Q"/output/{1_clean,2_cc} "$W/$name/"                                        # the same correlations
    cp "$Q/config.yaml" "$W/$name.yaml"
done
SET="python $HERE/../../scripts/set_config.py"
$SET "$W/wrong.yaml" output_dir="$W/wrong" cores=$N disp.reference=file disp.reference_file="$W/wrong.txt"
$SET "$W/model.yaml" output_dir="$W/model" cores=$N disp.reference=model disp.reference_file="$W/model.csv"
swant disp -c "$W/wrong.yaml"                                                           # WARNING: reference against ...
swant disp -c "$W/model.yaml"
python "$HERE/plot.py" "$Q/config.yaml" "$W/wrong.yaml" "$W/model.yaml" "$W/reference.png"
