# SWANT

[中文](index.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) turns the continuous records of a seismic array into a 3-D model of shear-wave velocity (Vs), with one command per step.

![True and recovered Vs of a synthetic array, at 0.3 km depth and in a section](figures/home.png)

*A test with a known answer: 100 stations over about 14 × 14 km. Red is slower and blue is faster than the surroundings. The basin, the fault zone and the deep fast body come back at their places, blurred and weaker than they are ([the example](examples/areal.md), [accuracy](accuracy.md)).*

::::{grid} 1 2 2 2
:gutter: 3

:::{grid-item-card} First time here
:link: quickstart
:link-type: doc

Install, then go from one day of noise to a model in about three minutes.
:::

:::{grid-item-card} Learn the basics
:link: basics/1_noise_to_waves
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

| Step | Command | What you get |
|---|---|---|
| [Prepare](tutorial/0_prepare.md) | `swant init` | a configuration file with suggested settings |
| [Clean](tutorial/1_clean.md) | `swant clean` | clean daily records and a map of the stations |
| [Correlate](tutorial/2_correlate.md) | `swant cc` | the waves between all pairs of stations |
| [Measure](tutorial/3_dispersion.md) | `swant disp` | phase and group velocities of every pair |
| [Invert](tutorial/4_inversion.md) | `swant inv` | the 3-D Vs model, as maps, sections and a table |
| [Test](tutorial/5_resolution.md) | `swant checker`, `swant resolution` | which structures can be trusted, at which depths |

Every step writes its settings, log, results and figures, to be looked at before the next one. It works for areal arrays and lines, from local dense (nodal) arrays to regional networks. Love waves, radial anisotropy, velocity maps, noise sources and more: [How to use each method](howto.md); all commands: [Parameters](parameters.md#options-on-the-command-line).

```{toctree}
:hidden:
:caption: Getting started

installation
quickstart
troubleshooting
```

```{toctree}
:hidden:
:glob:
:caption: Basics of ambient noise

basics/*
```

```{toctree}
:hidden:
:caption: User guide

tutorial
howto
```

```{toctree}
:hidden:
:glob:
:caption: Examples

gallery
examples/quick
examples/*
```

```{toctree}
:hidden:
:caption: Reference

parameters
init_rules
files
api
methods
references
```

```{toctree}
:hidden:
:caption: How far to trust it

tests
accuracy
limits
```

```{toctree}
:hidden:
:caption: Project

contributing
changelog
citing
```
