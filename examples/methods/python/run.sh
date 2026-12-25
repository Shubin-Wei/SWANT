#!/bin/bash
# A figure of your own from the results, in Python (docs/examples/python.md): my_figure.py on the quick example.
#
#   bash run.sh QUICK WORK       QUICK: the work folder of examples/quick, after its run.sh; WORK: a folder for the figure
set -e
[ -n "$2" ] || { echo "Usage: bash run.sh QUICK WORK   (QUICK: the work folder of examples/quick)" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
python "$HERE/my_figure.py" "$1/config.yaml" "$2/my_figure.png" --depth 0.4 --from -4.5 -2 --to 4.5 1.5
