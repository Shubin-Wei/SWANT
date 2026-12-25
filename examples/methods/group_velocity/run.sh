#!/bin/bash
# Group velocities in the inversion, on the quick example (docs/examples/group_velocity.md).
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick, after its run.sh; WORK: a new folder
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$1" && pwd) N=${3:-8}
W=$(mkdir -p "$2" && cd "$2" && pwd)
START=$Q/output/4_inv/data/start_model.csv                            # nodes and starting model of the phase velocities
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' "$START")

for data in group both; do
    mkdir -p "$W/$data"
    cp -r "$Q"/output/{1_clean,2_cc,3_disp} "$W/$data/"               # the same measurements
    cp "$Q/config.yaml" "$W/$data.yaml"
    python "$HERE/../../scripts/set_config.py" "$W/$data.yaml" output_dir="$W/$data" cores=$N inv.data=$data \
        inv.grid_km=0.5 inv.start_model_file="$START" inv.depths_km="[$DEPTHS]"
    swant inv -c "$W/$data.yaml"
done
python "$HERE/plot.py" "$Q/config.yaml" "$W/group.yaml" "$W/both.yaml" "$W/group_velocity.png"
