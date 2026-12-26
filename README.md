<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/_static/logo/logo-dark.svg">
    <img src="docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**Surface-Wave Ambient Noise Tomography, from local dense arrays to regional networks.**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/en/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.zh.md) | English

SWANT is a Python program that images the ground with the surface waves in ambient seismic noise: from continuous seismic records to a three-dimensional shear-velocity model. Each step is one command. It takes areal arrays and lines, records or existing correlations, Rayleigh and Love waves; besides Vs and Vsh it gives radial anisotropy and maps of phase and group velocity.

**Documentation: [shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/en/)**, with a [tutorial](https://shubin-wei.github.io/SWANT/en/tutorial/download.html), a [gallery](https://shubin-wei.github.io/SWANT/en/gallery/imaging.html) with the commands of every example, and [comparisons with true](https://shubin-wei.github.io/SWANT/en/validation/synthetic.html) and [published models](https://shubin-wei.github.io/SWANT/en/validation/published.html)

![The steps of SWANT, from continuous records to a tested velocity model](docs/figures/workflow.svg)

## Install

Linux, with conda (or mamba) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

Conda also installs GMT and PyGMT, which draw the figures.

## A two-minute example

One day of synthetic noise at 36 stations, from records to a 3-D Vs model on 8 cores:

```bash
bash examples/quick/run.sh ../swant_quick 8
```

The figures are in `../swant_quick/output/<step>/figures/`. To start with your own records, see [Preparing data](https://shubin-wei.github.io/SWANT/en/prepare.html).

## Citation

Please cite the methods you use, in particular Fang et al. (2015) for the 3-D inversion, and this software ([how](https://shubin-wei.github.io/SWANT/en/citing.html)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
