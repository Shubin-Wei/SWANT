# SWANT

**Surface-Wave Ambient Noise Tomography, from local dense arrays to regional networks: from continuous records to a 3-D shear-velocity model.**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.zh.md) | English

SWANT is a command-line tool for ambient-noise imaging with areal or linear arrays, from local dense (nodal) arrays to regional networks. It takes continuous vertical-component records and a station table, and gives Rayleigh-wave phase and group velocities between station pairs and a 3-D shear-wave velocity (Vs) model. With two horizontal components it also measures [Love waves](docs/tutorial/love_waves.md), and inverts both waves together for [radial anisotropy](docs/tutorial/joint_inversion.md). Each step writes its settings, log, results and figures, to be inspected before the next one.

![SWANT workflow](docs/figures/workflow.png)

*Workflow for the synthetic areal array. Top: one pair from recordings to dispersion curves (red lines are true curves). Bottom: array dispersion, 3-D model and a 2.5 km checkerboard (1 km depth, part 2). c and U denote phase and group velocity, FTAN is frequency–time analysis, and dVs is the relative Vs perturbation.*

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

Six hours of synthetic noise on a line of 81 stations, from the records to the Vs model in about seven minutes on 8 cores. In the folder of the repository:

```bash
python examples/scripts/make_waveforms.py line ../swant_demo --hours 6 --cores 8
cd ../swant_demo
swant init -o my.yaml --raw raw --stations stations.txt --out output --array line --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml ../SWANT/examples/line/settings.yaml

swant clean -c my.yaml      # match stations, clean and decimate the records
swant cc    -c my.yaml      # cross-correlate and stack
swant disp  -c my.yaml      # measure phase and group velocities
swant inv   -c my.yaml      # invert for Vs
```

The figures are in `output/<step>/figures/`. The [quick start](docs/quickstart.md) says what you should see in them and how to begin with your own records.

## Documentation

- [Quick start](docs/quickstart.md): the example above, then your own data
- [Tutorial](docs/tutorial.md): how to run each step and check its results; optional topics
- [Parameters](docs/parameters.md): settings, defaults and their basis; [input and output files](docs/files.md)
- [Methods](docs/methods.md): principles, formulas, sources, [limits](docs/methods/8_limits.md) and [what has been tested](docs/methods/10_tests.md)
- [Python functions](docs/api.md): run the steps and read the results from a script
- [Gallery](docs/gallery.md) and [examples](examples/README.md): synthetic data, figures and accuracy
- [Releases](https://github.com/Shubin-Wei/SWANT/releases): version changes

## Citation

Please cite the methods you use (listed in the [references](docs/references.md)), in particular Fang et al. (2015) for the 3-D inversion, and this software ([CITATION.cff](CITATION.cff)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
