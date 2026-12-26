# Tutorials

[中文](tutorial.zh.md) | English

Choose the result you want. Each tutorial of an imaging method starts from the data and ends with a comparison against the known answer; all commands are on its page.

## Imaging methods

| Tutorial | Result | Data |
|---|---|---|
| [Rayleigh waves](tutorial/rayleigh.md) | 3-D Vs | vertical records, or ZZ correlations |
| [Love waves](tutorial/love.md) | 3-D Vsh | records of two horizontal channels, or TT and RR correlations |
| [Joint inversion of Rayleigh and Love waves](tutorial/joint.md) | Vsv and Vsh/Vsv (radial anisotropy) | both of the above |
| [Phase and group velocity maps](tutorial/velocity_maps.md) | one map for each period | measured velocities of either wave |
| [Inversion of group velocities](tutorial/group_velocity.md) | 3-D Vs or Vsh | measured group velocities, with or without phase velocities |
| [Inversion with wave travel times](tutorial/wave_travel_times.md) | 3-D Vs or Vsh, for bodies about as small as the wavelength | measured phase velocities |

## Steps in common

All methods share the way from records to velocities. The tutorials give its commands; these pages say what to look at after each step and what to change.

| Step | Command | Result |
|---|---|---|
| [Prepare the input](tutorial/0_prepare.md) | `swant init` | a configuration file |
| [Clean the records](tutorial/1_clean.md) | `swant clean` | daily records on one time grid |
| [Correlate and stack](tutorial/2_correlate.md) | `swant cc` | one correlation for each pair of stations |
| [Measure dispersion](tutorial/3_dispersion.md) | `swant disp` | phase and group velocities of each pair |
| [Rerun, redraw and export](tutorial/reruns.md) | `swant figures`, `swant export-sac` | |
| [Your own figures in Python](tutorial/python.md) | `swant.api` | |

Every step writes a folder with `figures/`, `data/`, `log.txt` and `params.yaml` (the settings used). Look at the figures of a step before you start the next one.

## Data and arrays

| Page | When you need it |
|---|---|
| [Areal arrays](tutorial/areal.md) | Stations spread over an area |
| [Lines](tutorial/line.md) | Stations along a line; the result is a section |
| [Regional networks](tutorial/regional.md) | Stations tens of kilometres apart, periods of several seconds and more |
| [Existing correlations](tutorial/existing_correlations.md) | The data are correlations and not records |
| [Download open records](tutorial/download.md) | You have no records of your own, or want to add a permanent network |

## Corrections and tests

| Page | Step | When you need it |
|---|---|---|
| [Azimuths of horizontal channels](howto/azimuths.md) | after `swant clean` | Before every use of horizontal channels |
| [Reference curve](howto/reference.md) | in `swant disp` | The F-J spectrum is clear over part of the band only, or not at all |
| [Noise from one side](howto/noise_direction.md) | in `swant disp` | An areal array, and noise that comes mostly from one side |
| [Noise sources near the array](howto/noise_sources.md) | after `swant disp` | Some pairs show an arrival before the surface wave |
| [First higher mode](howto/higher_mode.md) | in `swant disp`, after a first inversion | A second ridge as strong as the fundamental mode |
| [Topography](howto/topography.md) | in `swant disp` and later steps | Slopes beyond about 0.1 |
| [Attenuation](howto/attenuation.md) | in `swant inv` | Loose ground, a wide band, and Q is known |
| [Smoothing weight](howto/smoothing_weight.md) | after `swant inv` | Before you interpret the strength of anomalies |
| [Checkerboard](howto/checkerboard.md) | after `swant inv` | To see which sizes of structure come back, at which depths |
| [Starting model](howto/starting_models.md) | after `swant inv` | Before you interpret the velocities themselves, above all near the bottom |
| [Averaging kernels and errors](howto/averaging_kernels.md) | after `swant inv` | Before you give a width, a depth or an error of a structure |

```{toctree}
:hidden:
:caption: Imaging methods

tutorial/rayleigh
tutorial/love
tutorial/joint
tutorial/velocity_maps
tutorial/group_velocity
tutorial/wave_travel_times
```

```{toctree}
:hidden:
:caption: Steps in common

tutorial/0_prepare
tutorial/1_clean
tutorial/2_correlate
tutorial/3_dispersion
tutorial/reruns
tutorial/python
```

```{toctree}
:hidden:
:caption: Data and arrays

tutorial/areal
tutorial/line
tutorial/regional
tutorial/existing_correlations
tutorial/download
```

```{toctree}
:hidden:
:caption: Corrections and tests

howto/azimuths
howto/reference
howto/noise_direction
howto/noise_sources
howto/higher_mode
howto/topography
howto/attenuation
howto/smoothing_weight
howto/checkerboard
howto/starting_models
howto/averaging_kernels
```
