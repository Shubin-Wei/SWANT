# SWANT

**Surface-Wave Ambient Noise Tomography, from local dense arrays to regional networks: from continuous records to a 3-D shear-velocity model.**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.zh.md) | English

SWANT is a command-line program for areal and line arrays, from local dense (nodal) arrays to regional networks. It turns continuous vertical-component records and a station table into phase and group velocities of Rayleigh waves between the stations, and then into a 3-D shear-wave velocity (Vs) model. Two horizontal components add [Love waves](docs/howto/love_waves.md) and [radial anisotropy](docs/howto/joint_inversion.md). Each step writes its settings, log, results and figures, to be inspected before the next one.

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

More in [Installation](docs/installation.md).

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

The figures are in `output/<step>/figures/`. The [quick start](docs/quickstart.md) says what you should see in them and how to begin with your own records.

## Documentation

| You want to | Read |
|---|---|
| learn the basics of ambient noise | [From noise to waves](docs/basics/1_noise_to_waves.md) and the pages after it |
| process your own array | [Tutorial](docs/tutorial.md), and [one page per method](docs/howto.md) |
| look up a setting or a file | [Parameters](docs/parameters.md), [input and output files](docs/files.md), [Python functions](docs/api.md) |
| understand an error message | [Troubleshooting](docs/troubleshooting.md) |
| know the theory, the tests and the limits | [Methods](docs/methods.md), [tests](docs/tests.md), [limits](docs/limits.md) |
| see results next to the true answer | [Gallery](docs/gallery.md) |

The same pages can be built as a website on your computer ([how](docs/contributing.md#change-the-documents)). What changed between versions: [Changelog](docs/changelog.md).

## Citation

Please cite the methods you use, in particular Fang et al. (2015) for the 3-D inversion, and this software ([how](docs/citing.md)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
