#!/bin/bash
# Correlations computed by another program, read from SAC files, and what the wrong phase convention does
# (docs/examples/existing_correlations.md).
#
#   bash run.sh QUICK WORK [CORES]       QUICK: the work folder of examples/quick, after its run.sh; WORK: a new folder
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK [CORES]   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$1" && pwd) N=${3:-8}
W=$(mkdir -p "$2" && cd "$2" && pwd)
SET="python $HERE/../../scripts/set_config.py"

# stand-in for another program: the correlations of the quick example as empirical Green's functions, -dC/dt
swant export-sac -c "$Q/config.yaml" -o "$W/sac_c"
python "$HERE/make_egf.py" "$W/sac_c" "$W/egf"

cd "$W"
for name in right wrong; do
    [ $name = right ] && convention=minus_dC/dt || convention=dC/dt
    swant init -o $name.yaml --correlations egf --stations "$Q/stations.txt" --out $name --velocity 0.8 3.4
    $SET $name.yaml cores=$N plots.relief=null correlations.convention=$convention
    swant cc -c $name.yaml                                            # figure: 2_cc/figures/phase_convention.png
    swant disp -c $name.yaml
done
python "$HERE/plot.py" "$Q/config.yaml" right.yaml wrong.yaml existing_correlations.png
