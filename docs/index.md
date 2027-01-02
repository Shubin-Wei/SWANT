# SWANT

[中文](index.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) is open-source software for imaging with the surface waves in ambient seismic noise. It covers all steps from continuous seismic records to a three-dimensional shear-velocity model: cleaning, cross-correlation, dispersion measurement, inversion and resolution tests. It is suited to dense arrays, lines of stations and regional networks.

## Steps and functions

::::{grid} 1 2 3 3
:gutter: 4
:class-container: steps

:::{grid-item}
[![Map of the stations](figures/home/data.png)](guide/data.md)

**[1. Data](guide/data.md)**

- [Download from data centres](guide/data.md#download)
- [Your own records](guide/data.md#records)
- [Existing correlations or dispersion curves](guide/data.md#existing-correlations)
:::
:::{grid-item}
[![Spectrogram of a record](figures/home/clean.png)](guide/cleaning.md)

**[2. Cleaning](guide/cleaning.md)**

- [Instrument responses and common times](guide/cleaning.md)
- [Orientation of horizontal channels](guide/cleaning.md#orientation-of-horizontal-channels)
:::
:::{grid-item}
[![Correlations against distance](figures/home/cc.png)](guide/correlation.md)

**[3. Cross-correlation](guide/correlation.md)**

- [Direction of the noise](guide/correlation.md#direction-of-the-noise)
- [Station clocks](guide/correlation.md#clock-errors)
- [Noise sources near the array](guide/correlation.md#noise-sources-near-the-array)
:::
:::{grid-item}
[![Phase velocity of a pair](figures/home/disp.png)](guide/dispersion.md)

**[4. Dispersion](guide/dispersion.md)**

- [Phase and group velocity of every pair](guide/dispersion.md)
- [Reference curve from the array spectrum](guide/dispersion.md#reference-curve)
- [Correction for noise from one side](guide/dispersion.md#noise-from-one-side)
:::
:::{grid-item}
[![Map of Vs at 40 km](figures/home/inv.png)](guide/inversion.md)

**[5–7. Inversion](guide/inversion.md)**

- [Three-dimensional Vs](guide/inversion.md)
- [Velocity maps and two-step inversion](guide/inversion.md#velocity-maps)
- [Radial anisotropy](guide/radial_anisotropy.md)
- [Azimuthal anisotropy](guide/azimuthal_anisotropy.md)
:::
:::{grid-item}
[![Recovered checkerboard](figures/home/checker.png)](guide/resolution.md)

**[8. Tests](guide/resolution.md)**

- [Checkerboard](guide/resolution.md#checkerboard)
- [Resolution length and standard deviation](guide/resolution.md#resolution-length-and-standard-deviation)
- [Averaging kernels](guide/resolution.md#averaging-kernels)
:::
::::

The [guide](guide/data.md) goes through these steps with records of the USArray. [Examples](examples/basin_fault.md) compare results with a true model, and [Validation](validation.md) compares SWANT with published models.

## Installation

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

See [Installation](installation.md) for the supported systems and a first example.

## Citation

Please cite this software, and Fang et al. (2015) if you use the three-dimensional inversion ([how to cite](citing.md)).

```{toctree}
:hidden:
:caption: Getting started

installation
```

```{toctree}
:hidden:
:caption: User guide

guide/data
guide/cleaning
guide/correlation
guide/dispersion
guide/inversion
guide/radial_anisotropy
guide/azimuthal_anisotropy
guide/resolution
```

```{toctree}
:hidden:
:caption: Examples

examples/basin_fault
examples/line_section
```

```{toctree}
:hidden:
:caption: Methods and validation

manual/index
limits
validation
references
```

```{toctree}
:hidden:
:caption: Reference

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
