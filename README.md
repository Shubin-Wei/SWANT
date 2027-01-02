<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/_static/logo/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**Surface-Wave Ambient Noise Tomography**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/en/)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://github.com/Shubin-Wei/SWANT/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/Shubin-Wei/SWANT/blob/main/LICENSE)

[中文](https://github.com/Shubin-Wei/SWANT/blob/main/README.zh.md) | English

SWANT is open-source software for imaging with the surface waves in ambient seismic noise. It covers all steps from continuous seismic records to a three-dimensional shear-velocity model: cleaning, cross-correlation, dispersion measurement, inversion and resolution tests. It is suited to dense arrays, lines of stations and regional networks.

- Shear velocity from Rayleigh or Love waves, by direct inversion or by velocity maps
- Radial and azimuthal anisotropy
- Checkerboards, averaging kernels and the standard deviation of the model
- Direction of the noise, sources near the array, orientation of sensors and station clocks

**Documentation: [shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/en/)**

![Vs at six depths from records of the USArray](https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/figures/regional/slices.svg)

*Shear velocity from three months of USArray records ([tutorial](https://shubin-wei.github.io/SWANT/en/tutorials/regional.html)).*

## Installation

On Linux, macOS, or Windows with WSL 2:

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

The page [Installation](https://shubin-wei.github.io/SWANT/en/installation.html) has a first example; [Preparing data](https://shubin-wei.github.io/SWANT/en/prepare.html) shows how to start with your own records.

## Citation

Please cite this software, and Fang et al. (2015) if you use the three-dimensional inversion ([how to cite](https://shubin-wei.github.io/SWANT/en/citing.html)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](https://github.com/Shubin-Wei/SWANT/blob/main/LICENSE).
