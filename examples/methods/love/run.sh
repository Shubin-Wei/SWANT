#!/bin/bash
# Love waves: the quick array again, now with records of the two horizontal channels -> transverse correlations ->
# phase velocities of Love waves -> 3-D Vsh model, compared with the true one (docs/gallery/love.md).  The
# nodes and the starting model of the inversion are those of the Rayleigh waves, so the quick example has to be run first.
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick; WORK: a new folder (about 0.5 GB)
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
START=$(cd "$1" && pwd)/output/4_inv/data/start_model.csv
W=$2 N=${3:-8}

python "$HERE/../../scripts/make_quick.py" "$W" --wave love --cores $N             # channels HHN and HHE
swant init -o "$W/config.yaml" --raw "$W/raw" --stations "$W/stations.txt" --out "$W/output" --wave love --velocity 0.6 3.4
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' "$START")           # the first column of start_model.csv
python "$HERE/../../scripts/set_config.py" "$W/config.yaml" cores=$N plots.relief=null \
    inv.start_model_file="$START" inv.depths_km="[$DEPTHS]"
swant clean -c "$W/config.yaml"
swant orient -c "$W/config.yaml"                                               # azimuths of the horizontal channels
swant cc -c "$W/config.yaml"
swant disp -c "$W/config.yaml"
swant inv -c "$W/config.yaml"
python "$HERE/compare.py" "$W/config.yaml"
