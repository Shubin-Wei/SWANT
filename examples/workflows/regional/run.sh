#!/bin/bash
# Open records of a regional broadband network: 20 stations of the USArray Transportable Array around the Uinta Mountains
# (Utah, Wyoming, Colorado), 1 Hz, two months -> phase velocities at 7-40 s, a Vs model of the crust, and a comparison
# with published phase velocities (docs/validation/published.md).
#
#   bash run.sh WORK [CORES]       WORK: a new folder (about 0.7 GB, of which 0.15 GB are downloaded); CORES: default 8
#
# Needs the internet: the records come from EarthScope (network TA, doi:10.7914/SN/TA), the published maps from the page
# of their author (USANT15, Ekstrom 2017, doi:10.1016/j.pepi.2017.07.010).  A repeated run fetches only what is missing.
set -e
export OPENBLAS_NUM_THREADS=1       # the solver is several times faster without the threads of the BLAS library
[ -n "$1" ] || { echo "Usage: bash run.sh WORK [CORES]   (WORK: a new folder for the data and results)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mkdir -p "$1" && cd "$1" && pwd)
N=${2:-8}

# add --list to see the stations and the size without downloading
swant download -o "$W/ta" --start 2007-12-01 --end 2008-01-31 --network TA \
    --region -112 -108 39.4 41.6 --channel LHZ
cd "$W"
[ -f config.yaml ] || swant init -o config.yaml --raw ta/waveforms --stations ta/stations.csv --response ta/responses --velocity 2.5 4.5 --out output
python "$HERE/../../scripts/set_config.py" config.yaml "$HERE/settings.yaml" cores=$N
swant clean -c config.yaml
swant cc -c config.yaml
swant disp -c config.yaml
swant maps -c config.yaml
swant inv -c config.yaml
swant checker -c config.yaml --size 100
python "$HERE/plot.py" config.yaml usant15 .                                       # comparison.png, model.png
