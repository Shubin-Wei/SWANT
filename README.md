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

SWANT images the ground with the surface waves in ambient seismic noise, one command per step, for areal arrays and lines. From continuous records or existing correlations it gives, [each with its own tutorial](https://shubin-wei.github.io/SWANT/en/tutorial.html): 3-D Vs from Rayleigh waves, 3-D Vsh from Love waves, radial anisotropy from both together, and maps of phase and group velocity. The inversion can use group velocities, and travel times of waves instead of rays.

**Documentation: [shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/en/)**, with a [gallery](https://shubin-wei.github.io/SWANT/en/gallery.html) and [comparisons with true and published models](https://shubin-wei.github.io/SWANT/en/comparison.html)

![Correlations, dispersion and Vs model of one array](docs/figures/home.png)

*Correlations, dispersion curves and the Vs model of a synthetic array of 100 stations.*

## Install

Linux, with conda (or mamba) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## Quickstart

One day of synthetic noise at 36 stations, from records to a 3-D Vs model in about three minutes on 8 cores. In the folder of the repository:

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

The figures are in `output/<step>/figures/`. How to read them and how to start with your own records: [quick start](https://shubin-wei.github.io/SWANT/en/quickstart.html).

## Citation

Please cite the methods you use, in particular Fang et al. (2015) for the 3-D inversion, and this software ([how](https://shubin-wei.github.io/SWANT/en/citing.html)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
