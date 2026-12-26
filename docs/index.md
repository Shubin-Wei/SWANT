# SWANT

[中文](index.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) turns the continuous records of a seismic array into a 3-D model of shear-wave velocity (Vs), with one command per step.

::::{div} home-buttons
:::{button-ref} quickstart
:ref-type: doc
:color: primary

Quick start
:::
:::{button-ref} gallery
:ref-type: doc
:color: primary
:outline:

Example gallery
:::
::::

:::{div} home-figure
![True and recovered Vs of a synthetic array, at 0.3 km depth and in a section](figures/home.png)

*A test with a known answer: 100 stations over about 14 × 14 km. Red is slower and blue is faster than the surroundings. The basin, the fault zone and the deep fast body come back at their places, blurred and weaker than they are ([the example](examples/areal.md), [accuracy](accuracy.md)).*
:::

::::{grid} 1 2 4 4
:gutter: 3
:class-container: home-entries

:::{grid-item-card} First time here
:link: quickstart
:link-type: doc

Install, then go from one day of noise to a model in about three minutes.
:::

:::{grid-item-card} Learn the basics
:link: basics
:link-type: doc

Why noise gives waves, what surface waves see, and what limits the picture.
:::

:::{grid-item-card} Process your own data
:link: tutorial
:link-type: doc

One page per step: the command, the figures to check, what to do when they look wrong.
:::

:::{grid-item-card} Look up a setting
:link: parameters
:link-type: doc

Every setting with its default and the reason for it.
:::
::::

## From records to a model

:::{div} home-steps
| Step | Command | What you get |
|---|---|---|
| [Prepare](tutorial/0_prepare.md) | `swant init` | a configuration file with suggested settings |
| [Clean](tutorial/1_clean.md) | `swant clean` | clean daily records and a map of the stations |
| [Correlate](tutorial/2_correlate.md) | `swant cc` | the waves between all pairs of stations |
| [Measure](tutorial/3_dispersion.md) | `swant disp` | phase and group velocities of every pair |
| [Invert](tutorial/4_inversion.md) | `swant inv` | the 3-D Vs model, as maps, sections and a table |
| [Test](tutorial/5_resolution.md) | `swant checker`, `swant resolution` | which structures can be trusted, at which depths |
:::

Every step writes its settings, log, results and figures, to be looked at before the next one. It works for areal arrays and lines, from local dense (nodal) arrays to regional networks. Love waves, radial anisotropy, velocity maps, noise sources and more: [How to use each method](howto.md); all commands: [Parameters](parameters.md#options-on-the-command-line).

## Examples

::::{grid} 1 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} From records to a 3-D model
:img-top: ../examples/quick/figures/quick.png
:img-alt: From records to a 3-D model
:link: examples/quick
:link-type: doc

One day of records of 36 stations, the four main steps.
:::

:::{grid-item-card} A noise source inside the array
:img-top: ../examples/methods/noise_sources/figures/noise_sources.png
:img-alt: A noise source inside the array
:link: examples/noise_sources
:link-type: doc

Finding it, and what it does to the velocities.
:::

:::{grid-item-card} A full line
:img-top: ../examples/workflows/line/figures/5_inversion.png
:img-alt: A full line
:link: examples/line
:link-type: doc

81 stations over 16 km.
:::
::::

All examples are in the [gallery](gallery.md).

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
reliability
```

```{toctree}
:hidden:
:caption: Help and development

troubleshooting
changelog
contributing
citing
```
