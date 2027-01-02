#!/bin/bash
# The quick example from records to a model, compared with the truth: bash tests/quick.sh WORK CORES
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1" && cd "$1"
export OPENBLAS_NUM_THREADS=1
swant example quick -o data --cores "$2"
swant init -o quick.yaml --raw data/raw --stations data/stations.txt --out output --velocity 0.4 3.4 --cores "$2"
for step in clean cc disp inv; do
    swant $step -c quick.yaml --cores "$2"
done
python "$HERE/against_truth.py" quick.yaml --least 0.58 # correlations of 0.63-0.90 down to 2 km
