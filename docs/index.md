# SWANT

[中文](index.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) is open-source software for imaging with the surface waves in ambient seismic noise. It covers all steps from continuous seismic records to a three-dimensional shear-velocity model: cleaning, cross-correlation, dispersion measurement, inversion and resolution tests. It is suited to dense arrays, lines of stations and regional networks.

## Workflow

::::{grid} 2 3 6 6
:gutter: 4
:class-container: steps

:::{grid-item-card} Data
:img-top: figures/home/data.png
:img-alt: Map of the stations
:link: tutorials/regional
:link-type: doc

`swant download`
:::
:::{grid-item-card} Cleaning
:img-top: figures/home/clean.png
:img-alt: Spectrogram of a record
:link: tutorials/regional
:link-type: doc

`swant clean`
:::
:::{grid-item-card} Correlation
:img-top: figures/home/cc.png
:img-alt: Correlations against distance
:link: tutorials/regional
:link-type: doc

`swant cc`
:::
:::{grid-item-card} Dispersion
:img-top: figures/home/disp.png
:img-alt: Phase velocity of a pair
:link: tutorials/regional
:link-type: doc

`swant disp`
:::
:::{grid-item-card} Inversion
:img-top: figures/home/inv.png
:img-alt: Map of Vs at 40 km
:link: tutorials/regional
:link-type: doc

`swant inv`
:::
:::{grid-item-card} Tests
:img-top: figures/home/checker.png
:img-alt: Recovered checkerboard
:link: features/tests
:link-type: doc

`swant checker`
:::
::::

The tutorial [Regional network](tutorials/regional.md) goes through these steps with records of the USArray.

## Features

::::{div} features

Three-dimensional shear velocity
: Direct inversion of the travel times of Rayleigh or Love waves, or velocity maps of each period followed by an inversion at every point.

Radial anisotropy
: Joint inversion of Rayleigh and Love waves for Vsv and Vsh/Vsv.

Azimuthal anisotropy
: Direction and strength of fast velocity at each depth below regional networks.

Resolution and errors
: Checkerboards, averaging kernels, resolution length and the standard deviation of the shear velocity.

Noise sources and station checks
: Direction of the noise, sources near the array, orientation of horizontal channels and station clocks.

::::

## Installation

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

See [Installation](installation.md) for the supported systems and a first example. Functions that are planned are listed in the [roadmap](roadmap.md).

```{toctree}
:hidden:
:caption: Getting started

installation
prepare
```

```{toctree}
:hidden:
:caption: Tutorials

tutorials/regional
tutorials/dense
tutorials/line
tutorials/anisotropy
```

```{toctree}
:hidden:
:caption: Features

features/data
features/correlation
features/dispersion
features/inversion
features/tests
```

```{toctree}
:hidden:
:caption: Reference

validation
manual/index
commands
parameters
files
troubleshooting
api
```

```{toctree}
:hidden:
:caption: About

roadmap
citing
changelog
```
