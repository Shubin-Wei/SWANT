#!/bin/bash
# Noise mostly from one side: the bias of the phase velocities and its correction (docs/gallery/noise_direction.md).
#
#   bash run.sh WORK [CORES]       WORK: a new folder for the data and results (about 60 MB); CORES: default 8
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh WORK [CORES]   (WORK: a new folder for the data and results)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mkdir -p "$1" && cd "$1" && pwd)
N=${2:-8}
SET="python $HERE/../../scripts/set_config.py"

python "$HERE/make_correlations.py" "$W"                                           # W/ZZ, W/stations.txt
cd "$W"
swant init -o measured.yaml --correlations ZZ --stations stations.txt --out measured --velocity 0.8 3.4
$SET measured.yaml cores=$N plots.relief=null correlations.convention=C disp.fmax_hz=3
swant cc -c measured.yaml                                                          # measured/2_cc/figures/noise_direction.png
swant disp -c measured.yaml

mkdir -p corrected && cp -r measured/2_cc corrected/                               # the same correlations
cp measured.yaml corrected.yaml
$SET corrected.yaml output_dir=corrected disp.direction_correction=true
swant disp -c corrected.yaml
python "$HERE/compare.py" measured.yaml corrected.yaml
