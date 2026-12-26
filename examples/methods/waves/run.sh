#!/bin/bash
# Travel times of rays and of waves in the inversion, over ground with two small slow bodies (docs/tutorial/wave_travel_times.md).
#
#   bash run.sh WORK [CORES]       WORK: a new folder for the correlations and results (about 60 MB); CORES: default 8
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh WORK [CORES]   (WORK: a new folder for the data and results)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mkdir -p "$1" && cd "$1" && pwd)
N=${2:-8}
SET="python $HERE/../../scripts/set_config.py"

python "$HERE/make_correlations.py" "$W" --cores $N                    # SAC files, their times found from the wave equation
cd "$W"
swant init -o rays.yaml --correlations ZZ --stations stations.txt --out rays --velocity 0.8 3.4
# nodes 0.4 km apart: four across the small body; measurements up to 2.5 Hz, that suit them
$SET rays.yaml cores=$N plots.relief=null correlations.convention=C disp.fmax_hz=2.5 inv.grid_km=0.4
swant cc -c rays.yaml
swant disp -c rays.yaml
swant inv -c rays.yaml
mkdir -p waves
cp -r rays/{2_cc,3_disp} waves/                                        # the same measurements
cp rays.yaml waves.yaml
$SET waves.yaml output_dir="$W/waves" inv.travel_times=waves
swant inv -c waves.yaml
python "$HERE/plot.py" rays.yaml waves.yaml times.csv waves.png
