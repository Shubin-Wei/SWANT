<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/_static/logo/logo-dark.svg">
    <img src="docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**Surface-Wave Ambient Noise Tomography, from local dense arrays to regional networks: from continuous records to a 3-D shear-velocity model.**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/en/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.zh.md) | English

SWANT turns the continuous records of a seismic array into a 3-D shear-wave velocity (Vs) model, one command per step. It works for areal arrays and lines, with Rayleigh and Love waves.

**Tutorial, examples and reference: [shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/en/)**

![True Vs and the model recovered from it on a synthetic array: maps at 0.3 km depth and a section](docs/figures/home.png)

*A test with a known answer: 100 stations over about 14 × 14 km. Left: the true model; right: what SWANT recovers. Red is slower than the surroundings, blue faster.*

## Install

Linux, with conda (or mamba) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## Shortest example

One day of synthetic noise at 36 stations, from the records to a 3-D Vs model in about three minutes on 8 cores. In the folder of the repository:

```bash
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # no terrain: an invented place

swant clean -c my.yaml      # match stations, clean and decimate the records
swant cc    -c my.yaml      # cross-correlate and stack
swant disp  -c my.yaml      # measure phase and group velocities
swant inv   -c my.yaml      # invert for Vs
```

The figures are in `output/<step>/figures/`. What you should see in them, and how to begin with your own records: [quick start](https://shubin-wei.github.io/SWANT/en/quickstart.html).

## Citation

Please cite the methods you use, in particular Fang et al. (2015) for the 3-D inversion, and this software ([how](https://shubin-wei.github.io/SWANT/en/citing.html)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
