# SWANT

[中文](index.zh.md) | English

**SWANT** (*Surface-Wave Ambient Noise Tomography*) images shear-wave velocity (Vs) from ambient seismic noise. It covers the whole way from continuous records to a 3-D model: cleaning, cross-correlation, phase and group velocities, inversion and resolution tests, with one command per step. It works for areal arrays and lines, from dense local arrays to regional networks, with Rayleigh and Love waves.

![Correlations, dispersion and Vs model of one array](figures/home.png)

## Quickstart

Install SWANT with [conda](https://docs.conda.io/projects/conda/en/latest/user-guide/index.html):

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
```

Then process your records:

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
swant clean -c my.yaml      # prepare the records
swant cc    -c my.yaml      # cross-correlate and stack
swant disp  -c my.yaml      # measure phase and group velocities
swant inv   -c my.yaml      # invert for Vs
```

No data at hand? The [quick start](quickstart.md) makes a small data set and takes it through all steps in about three minutes.

## Documentation

- [Quick start](quickstart.md): a first model in a few minutes
- [Tutorial](tutorial.md): every step with its figures and settings
- [Gallery](gallery.md): examples to run and adapt
- [How-to guides](howto.md): Love waves, radial anisotropy, topography, open data and more
- [Background](basics.md): ambient noise and surface waves in seven short chapters
- [Parameters](parameters.md), [files](files.md), [Python functions](api.md) and [methods](methods.md): the reference

## Getting help

Look in [Troubleshooting](troubleshooting.md) first. For questions and bug reports, [open an issue](https://github.com/Shubin-Wei/SWANT/issues) on GitHub.

## Citing SWANT

If SWANT contributes to a publication, please cite the software and the methods you used: see [How to cite](citing.md).

```{toctree}
:hidden:
:caption: Getting started

installation
quickstart
```

```{toctree}
:hidden:
:caption: User guide

tutorial
gallery
howto
basics
```

```{toctree}
:hidden:
:caption: Reference

parameters
files
api
methods
limits
references
```

```{toctree}
:hidden:
:caption: Help and development

troubleshooting
changelog
contributing
citing
```
