# Tutorials

[中文](tutorial.zh.md) | English

Start with the result you want: its tutorial goes from the data to a comparison with the known answer, with all commands on one page. The other pages follow the order of the work and take up one question each.

## What you get

| Tutorial | Result | Data |
|---|---|---|
| [Phase and group velocity maps](tutorial/velocity_maps.md) | one map for each period | measured velocities of either wave |
| [Rayleigh waves](tutorial/rayleigh.md) | 3-D Vs | vertical records, or ZZ correlations |
| [Love waves](tutorial/love.md) | 3-D Vsh | records of two horizontal channels, or TT and RR correlations |
| [Joint inversion of Rayleigh and Love waves](tutorial/joint.md) | Vsv and Vsh/Vsv (radial anisotropy) | both of the above |

## Steps in common

Every result needs these four steps first, for each wave. The tutorials give the commands; these pages say what to look at after each step and what to change.

| Step | Command | Result |
|---|---|---|
| [Prepare the input](tutorial/0_prepare.md) | `swant init` | a configuration file |
| [Clean the records](tutorial/1_clean.md) | `swant clean` | daily records on one time grid |
| [Correlate and stack](tutorial/2_correlate.md) | `swant cc` | one correlation for each pair of stations |
| [Measure dispersion](tutorial/3_dispersion.md) | `swant disp` | phase and group velocities of each pair |

Every step writes a folder with `figures/`, `data/`, `log.txt` and `params.yaml` (the settings used). Look at the figures of a step before you start the next one.

## Kinds of array

| Page | Stations |
|---|---|
| [Areal arrays](tutorial/areal.md) | spread over an area |
| [Lines](tutorial/line.md) | along a line; the result is a section |
| [Regional networks](tutorial/regional.md) | tens of kilometres apart, for periods of several seconds and more |

## Where the data come from

The tutorials start from your own continuous records. Two other ways to begin:

| Page | When you need it |
|---|---|
| [Existing correlations](tutorial/existing_correlations.md) | You have correlations and not records |
| [Download open records](tutorial/download.md) | You have no records of your own, or want to add a permanent network |

## Check the data

| Page | Step | When you need it |
|---|---|---|
| [Azimuths of horizontal channels](howto/azimuths.md) | after `swant clean` | Before every use of horizontal channels |
| [Reference curve](howto/reference.md) | in `swant disp` | The F-J spectrum is clear over part of the band only, or not at all |
| [Noise sources near the array](howto/noise_sources.md) | after `swant disp` | Some pairs show an arrival before the surface wave |

## Corrections

All are off unless you set them.

| Page | Step | When you need it |
|---|---|---|
| [Noise from one side](howto/noise_direction.md) | in `swant disp` | An areal array, and noise that comes mostly from one side |
| [First higher mode](howto/higher_mode.md) | in `swant disp`, after a first inversion | A second ridge as strong as the fundamental mode |
| [Topography](howto/topography.md) | in `swant disp` and later steps | Slopes beyond about 0.1 |
| [Attenuation](howto/attenuation.md) | in `swant inv` | Loose ground, a wide band, and Q is known |

## Options of the inversion

The inversions use phase velocities and rays unless you change these settings:

| Page | Setting | Works for | When you need it |
|---|---|---|---|
| [Group velocities](tutorial/group_velocity.md) | `inv.data: group` or `both` | 3-D Vs and Vsh, not the joint inversion | The number of cycles of the phase cannot be settled, or to see whether both kinds of data agree |
| [Travel times of waves](tutorial/wave_travel_times.md) | `inv.travel_times: waves` | every result from phase velocities, not together with topography | Structures up to about two wavelengths wide matter |

## Choose and test the model

After `swant inv`, before you interpret the model:

| Page | What it tells you |
|---|---|
| [Smoothing weight](howto/smoothing_weight.md) | how strong the anomalies should be |
| [Checkerboard](howto/checkerboard.md) | which sizes of structure come back, at which depths |
| [Starting model](howto/starting_models.md) | how much the velocities themselves depend on it, above all near the bottom |
| [Averaging kernels and errors](howto/averaging_kernels.md) | the width, the depth range and the error behind each value |

## After a run

| Page | Tool |
|---|---|
| [Rerun, redraw and export](tutorial/reruns.md) | `swant figures`, `swant export-sac` |
| [Your own figures in Python](tutorial/python.md) | `swant.api` |

```{toctree}
:hidden:
:caption: What you get

tutorial/velocity_maps
tutorial/rayleigh
tutorial/love
tutorial/joint
```

```{toctree}
:hidden:
:caption: Steps in common

tutorial/0_prepare
tutorial/1_clean
tutorial/2_correlate
tutorial/3_dispersion
```

```{toctree}
:hidden:
:caption: Kinds of array

tutorial/areal
tutorial/line
tutorial/regional
```

```{toctree}
:hidden:
:caption: Where the data come from

tutorial/existing_correlations
tutorial/download
```

```{toctree}
:hidden:
:caption: Check the data

howto/azimuths
howto/reference
howto/noise_sources
```

```{toctree}
:hidden:
:caption: Corrections

howto/noise_direction
howto/higher_mode
howto/topography
howto/attenuation
```

```{toctree}
:hidden:
:caption: Options of the inversion

tutorial/group_velocity
tutorial/wave_travel_times
```

```{toctree}
:hidden:
:caption: Choose and test the model

howto/smoothing_weight
howto/checkerboard
howto/starting_models
howto/averaging_kernels
```

```{toctree}
:hidden:
:caption: After a run

tutorial/reruns
tutorial/python
```
