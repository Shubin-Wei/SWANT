# SWANT documentation

[中文](index.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) turns continuous seismic records of an array into a 3-D shear-wave velocity (Vs) model. It is a command-line program for areal and line arrays, from local dense (nodal) arrays to regional networks: it correlates the ambient noise of station pairs, measures the phase and group velocities of the Rayleigh or Love waves in the correlations, and inverts their travel times. Every step writes its settings, log, results and figures, to be inspected before the next step.

![SWANT workflow](figures/workflow.png)

*Workflow on the synthetic areal array. Top two rows: the four main steps, for one station pair and for all pairs (black lines: true curves). Bottom row, optional: L-curve, 2.5 km checkerboard, averaging kernel, and joint inversion with Love waves (from the [joint example](../examples/README.md#joint-vsv-and-vshvsv)). c and U: phase and group velocity; dVs: Vs perturbation.*

## Where to go

| You want to | Read |
|---|---|
| install the program | [Installation](installation.md) |
| see it run within minutes, without data of your own | [Quick start](quickstart.md) |
| process your own array, step by step | [Tutorial](tutorial.md) |
| look up a setting, or see why it has its default value | [Parameters](parameters.md) |
| prepare the input files, or read the results | [Input and output files](files.md) |
| understand what a step computes, and how far to trust it | [Methods](methods.md) |
| call the steps from Python | [Python interface](api.md) |
| see results next to the true answer | [Gallery](gallery.md) |

## The commands

| Command | Purpose | Result directory |
|---|---|---|
| `swant download` (optional) | Fetch continuous records, responses and a station table from open data centres | chosen with `-o` |
| `swant clean` | Match stations, clean daily records and decimate | `1_clean` |
| `swant orient` (optional) | Check the azimuths of horizontal channels against each other | `5_orientation` |
| `swant cc` | Cross-correlate and stack station pairs | `2_cc` |
| `swant disp` | Measure and quality-check dispersion (wave speed versus frequency) | `3_disp` |
| `swant inv` | Invert travel times for a 3-D Vs model | `4_inv` |
| `swant lcurve` (optional) | Inspect the trade-off between fit and smoothing | `5_lcurve` |
| `swant resolution` (optional) | Averaging kernels: over which width and depth range the model is an average | `5_resolution` |
| `swant checker` | Test recovery of structures at different scales | `5_checker_<size>km` |

`swant joint`, optional, inverts Rayleigh and Love waves together (`5_joint`), and `swant export-sac` writes the stacked correlations as SAC files.

```{toctree}
:hidden:
:caption: Getting started

installation
quickstart
```

```{toctree}
:hidden:
:caption: Basics

1. From noise to waves <basics/1_noise_to_waves>
2. Surface waves and depth <basics/2_surface_waves>
3. Phase and group velocity <basics/3_phase_and_group>
4. Uneven noise <basics/4_uneven_noise>
5. From dispersion to Vs <basics/5_dispersion_to_vs>
6. Resolution <basics/6_resolution>
7. Designing an array <basics/7_array_design>
```

```{toctree}
:hidden:
:caption: Tutorial

Overview <tutorial>
tutorial/0_prepare
tutorial/1_clean
tutorial/2_correlate
tutorial/3_dispersion
tutorial/4_inversion
tutorial/5_resolution
tutorial/6_reruns
```

```{toctree}
:hidden:
:caption: Optional topics

Open data centres <tutorial/download>
Existing correlations <tutorial/existing_correlations>
Uneven noise sources <tutorial/noise_direction>
Updating the reference <tutorial/reference_update>
Smoothing weight <tutorial/smoothing_weight>
Love waves <tutorial/love_waves>
Joint inversion <tutorial/joint_inversion>
```

```{toctree}
:hidden:
:caption: Reference

parameters
init_rules
files
api
```

```{toctree}
:hidden:
:caption: Methods

Overview <methods>
1. Noise correlations <methods/1_principle>
2. Cleaning <methods/2_cleaning>
3. Correlation and stack <methods/3_correlation>
3b. Noise sources inside or beside the array <methods/3b_noise_sources>
4. Reference curve <methods/4_reference>
5. Phase and group velocities <methods/5_dispersion>
5b. Love waves <methods/5b_love_waves>
6. 3-D inversion <methods/6_inversion>
6b. Joint inversion <methods/6b_joint_inversion>
6c. Velocity maps <methods/6c_period_maps>
7. Resolution <methods/7_resolution>
8. Limits <methods/8_limits>
9. Accuracy <methods/9_accuracy>
10. What has been tested <methods/10_tests>
references
```

```{toctree}
:hidden:
:caption: Examples

gallery
```
