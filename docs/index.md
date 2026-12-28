# SWANT

[中文](index.zh.md) | English

**SWANT** (*Surface-Wave Ambient Noise Tomography*) is a Python program that images the ground with the surface waves in ambient seismic noise: from continuous seismic records to a three-dimensional shear-velocity model.

Correlating the noise recorded at two stations gives the surface wave that travels between them. Its speed changes with period, because waves of longer period reach deeper. SWANT measures these speeds for every pair of stations and inverts them for the shear velocity (Vs) below the array. Each step is one command, writes its results to its own folder and draws figures to check them.

## Workflow

![The steps of SWANT, from continuous records to a tested velocity model](figures/workflow.svg)

The [tutorial](tutorial/download.md) goes through these steps with open records from the region around Yellowstone.

## Features

| | |
|---|---|
| **Arrays** | [areal arrays](gallery/dense_array.md) and [lines](gallery/line.md), from dense arrays a few kilometres wide to [networks of hundreds of kilometres](tutorial/download.md) and more |
| **Input** | [local continuous records](prepare.md) in any format ObsPy reads, such as miniSEED and SAC; [download from FDSN data centres](tutorial/download.md); [existing correlations](gallery/existing_correlations.md) in SAC files; [existing dispersion](gallery/existing_dispersion.md) |
| **Waves** | [Rayleigh waves](tutorial/dispersion.md) (vertical component) and [Love waves](gallery/love.md) (two horizontal components) |
| **Dispersion** | [a reference curve](gallery/reference_curve.md) from the frequency–Bessel (F-J) spectrum of the array; [phase and group velocities](tutorial/dispersion.md) of each pair of stations |
| **Imaging** | [phase- and group-velocity maps](gallery/velocity_maps.md) of each period; [direct inversion of travel times](tutorial/inversion.md) for 3-D Vsv or Vsh; [joint inversion](gallery/radial_anisotropy.md) of both waves for radial anisotropy |
| **Travel times** | [bent rays](tutorial/inversion.md), or [the wave equation](gallery/wave_travel_times.md) for structures about as wide as the wavelength |
| **Corrections** | [uneven noise directions](gallery/noise_direction.md), [the first higher mode](gallery/higher_mode.md), [topography](gallery/topography.md), [attenuation](gallery/attenuation.md) |
| **Noise sources** | [direction of the noise](tutorial/correlate.md#direction-of-the-noise); [position of sources near the array](gallery/noise_sources.md) |
| **Tests of the model** | [checkerboard](gallery/checkerboard.md), [resolution length and errors](gallery/averaging_kernels.md), [smoothing weight](gallery/smoothing_weight.md) (L-curve), [starting model](gallery/starting_models.md) |
| **Use** | [one command per step](commands.md), one [configuration file](parameters.md); results as CSV and HDF5, [read from Python](api.md); [figures drawn with GMT](gallery/imaging.md) |

Azimuthal anisotropy, monitoring of velocity changes with time and body-wave imaging are not included.

## Installation

On Linux, with conda and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

[Installation](installation.md) also has an example that runs in two minutes.

## Citation

If you use SWANT in a publication, please cite the program and the methods you used. [How to cite](citing.md) lists the papers. Questions and bug reports are welcome as [issues on GitHub](https://github.com/Shubin-Wei/SWANT/issues).

```{toctree}
:hidden:
:caption: Getting started

installation
prepare
```

```{toctree}
:hidden:
:caption: Tutorial

tutorial/download
tutorial/clean
tutorial/correlate
tutorial/dispersion
tutorial/inversion
tutorial/checks
```

```{toctree}
:hidden:
:caption: Gallery

Imaging <gallery/imaging>
Data <gallery/data>
Corrections <gallery/corrections>
Checks <gallery/checks>
```

```{toctree}
:hidden:
:caption: Validation

validation/synthetic
validation/published
validation/steps
```

```{toctree}
:hidden:
:caption: Manual

manual/index
limits
commands
parameters
files
troubleshooting
api
```

```{toctree}
:hidden:
:caption: About

citing
references
changelog
contributing
```
