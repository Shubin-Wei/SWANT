# How to use each method

[中文](howto.zh.md) | English

One page per method, beside the main line of the [tutorial](tutorial.md). Every page has the same parts: what it does, when to use it and when not, commands to copy, the figures to look at, the limits with their numbers, and links to the example, the principle and the settings.

## Input

| Page | When you need it |
|---|---|
| [Download records from open data centres](howto/download.md) | You have no records of your own, or want to add a permanent network |
| [Start from correlations computed elsewhere](howto/existing_correlations.md) | A data set gives correlations and not records |

## Measurement

| Page | When you need it |
|---|---|
| [Measure Love waves](howto/love_waves.md) | The stations have horizontal components |
| [Check the azimuths of horizontal channels](howto/azimuths.md) | Before every use of horizontal components |
| [Correct for noise from one side](howto/noise_direction.md) | An areal array, and noise that comes mostly from one side |
| [Find noise sources near the array](howto/noise_sources.md) | Some pairs show an arrival before the surface wave |
| [Set or update the reference curve](howto/reference.md) | The F-J spectrum is clear over part of the band only, or not at all |
| [Correct for the first higher mode](howto/higher_mode.md) | A second ridge as strong as the fundamental mode |
| [Work in steep terrain](howto/topography.md) | Slopes beyond about 0.1 |

## Inversion

| Page | When you need it |
|---|---|
| [Map phase and group velocities](howto/velocity_maps.md) | To see the measurements as maps before any depth is involved |
| [Choose the smoothing weight](howto/smoothing_weight.md) | Before you interpret the strength of anomalies |
| [Invert Rayleigh and Love waves together](howto/joint_inversion.md) | You want Vsv, Vsh and radial anisotropy |
| [Image bodies about as small as the wavelength](howto/wave_travel_times.md) | Structures up to about two wavelengths wide matter |
| [Account for attenuation](howto/attenuation.md) | Loose ground, a wide band, and Q is known |

## Resolution

| Page | When you need it |
|---|---|
| [Test the resolution with a checkerboard](howto/checkerboard.md) | To see which sizes of structure come back, at which depths |
| [See what each value of the model is an average of](howto/averaging_kernels.md) | Before you give a width, a depth or an error of a structure |

```{toctree}
:hidden:

howto/download
howto/existing_correlations
howto/love_waves
howto/azimuths
howto/noise_direction
howto/noise_sources
howto/reference
howto/higher_mode
howto/topography
howto/velocity_maps
howto/smoothing_weight
howto/joint_inversion
howto/wave_travel_times
howto/attenuation
howto/checkerboard
howto/averaging_kernels
```
