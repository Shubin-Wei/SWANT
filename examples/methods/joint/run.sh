#!/bin/bash
# Joint inversion of Rayleigh and Love waves for Vsv and Vsh/Vsv (docs/gallery/radial_anisotropy.md).  It starts from
# correlations computed elsewhere, SAC files: here from theory, for the quick array in a model with two areas where Vsh
# and Vsv differ.
#
#   bash run.sh WORK [CORES]       WORK: a new folder for the data and results (about 0.1 GB)
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh WORK [CORES]   (WORK: a new folder for the data and results)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mkdir -p "$1" && cd "$1" && pwd)
N=${2:-8}
SET="python $HERE/../../scripts/set_config.py"
# the reasons for these settings: docs/gallery/radial_anisotropy.md
COMMON="cores=$N plots.relief=null plots.dpi=150 correlations.convention=C disp.fmax_hz=4 inv.grid_km=0.7"

python "$HERE/make_correlations.py" "$W"                                           # W/ZZ, W/TT, W/RR, W/stations.txt
cd "$W"
swant init -o rayleigh.yaml --correlations ZZ --stations stations.txt --out rayleigh --velocity 0.6 3.4
$SET rayleigh.yaml $COMMON joint.love_config=love.yaml
swant cc -c rayleigh.yaml
swant disp -c rayleigh.yaml
swant inv -c rayleigh.yaml

swant init -o love.yaml --correlations TT --stations stations.txt --out love --wave love --velocity 0.6 3.4
START=rayleigh/4_inv/data/start_model.csv                                          # nodes and starting model for Love
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' $START)
$SET love.yaml $COMMON correlations.folder_rr=RR inv.start_model_file=$START inv.depths_km="[$DEPTHS]"
swant cc -c love.yaml
swant disp -c love.yaml
swant inv -c love.yaml

swant joint -c rayleigh.yaml                                                       # figures: rayleigh/5_joint/figures
python "$HERE/plot.py" rayleigh.yaml joint.png
