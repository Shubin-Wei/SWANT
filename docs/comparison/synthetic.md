# Synthetic data against the truth

[中文](synthetic.zh.md) | English

The data are computed for a known model and processed like measured ones, so every number can be compared with the truth. All comparisons can be repeated with the scripts in `examples/`.

## Models of Vs and Vsh

**Data.** 36 stations over 11 × 11 km, one day of records at 10 Hz, over flat layers with a basin, a fault zone and a buried pluton ([the true model](../quickstart.md#the-true-model)).

**What was done.** `clean`, `cc`, `disp` and `inv` with the suggested settings of `swant init` and the starting model that SWANT finds itself; the Love waves start from that of the Rayleigh waves. The true and the recovered Vs perturbation are compared at the nodes with data.

| Correlation at depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Rayleigh waves, phase | 0.80 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| Rayleigh waves, group | 0.48 | 0.66 | 0.70 | 0.57 | 0.58 | 0.48 | 0.18 |
| Rayleigh waves, both | 0.74 | 0.84 | 0.81 | 0.72 | 0.78 | 0.77 | 0.63 |
| Love waves, phase | 0.83 | 0.82 | 0.63 | 0.53 | 0.62 | 0.55 | 0.50 |

| Share of the amplitude at depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Rayleigh waves, phase | 0.49 | 0.60 | 0.63 | 0.74 | 0.70 | 0.64 | 0.49 |
| Rayleigh waves, group | 0.30 | 0.41 | 0.54 | 0.55 | 0.40 | 0.33 | 0.16 |
| Rayleigh waves, both | 0.51 | 0.68 | 0.73 | 0.71 | 0.61 | 0.65 | 0.55 |
| Love waves, phase | 0.82 | 0.84 | 0.68 | 0.54 | 0.39 | 0.33 | 0.35 |

*Rayleigh waves (phase) and Love waves: SWANT 4.1.0; the others: 4.0.0. Scripts: `examples/quick`, `examples/methods/group_velocity`, `examples/methods/love`.*

**What follows.** The structures are in place, their edges are blurred and their strength is reduced. Love waves are the better data near the surface and the weaker ones below 0.4 km. Group velocities alone do worse than phase velocities at every depth.

Figures and commands: [Rayleigh waves](../tutorial/rayleigh.md#compared-with-the-true-model), [Love waves](../tutorial/love.md#compared-with-the-true-model), [group velocities](../tutorial/group_velocity.md#compared-with-the-true-model).

## Both waves

**Data.** Correlations of the same 36 stations from theory, 2 % noise. Vsh is 10 % higher than Vsv in one area and 10 % lower in another, from the surface to 1 km.

**What was done.** `cc`, `disp` and `inv` for each wave, then `swant joint`.

| Median Vsh/Vsv at depth (km) | 0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.75 | 1.5 |
|---|---|---|---|---|---|---|---|---|
| True, first area | 1.10 | 1.10 | 1.10 | 1.10 | 1.10 | 1.10 | 1.10 | 1.00 |
| Recovered | 1.113 | 1.124 | 1.113 | 1.085 | 1.053 | 1.030 | 0.999 | 0.975 |
| True, second area | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 1.00 |
| Recovered | 0.877 | 0.900 | 0.917 | 0.915 | 0.908 | 0.904 | 0.908 | 0.950 |
| Recovered outside, true 1.00 | 0.969 | 0.996 | 1.021 | 1.022 | 1.014 | 1.007 | 0.991 | 0.982 |

*SWANT 4.0.0. Script: `examples/methods/joint`.*

**What follows.** Both areas are found with nearly the right strength down to 0.3 km. The +10 % is lost below 0.5 km, and the −10 % continues below its true base. Where nothing is anisotropic the ratio still departs from 1 by up to 0.03. Figure and fit of the data: [Both waves together](../tutorial/joint.md#compared-with-the-true-model).

## Maps of velocity

**Data.** Those of the first section.

**What was done.** `swant maps` after `swant disp`; the true maps are computed from the true model.

| Period (s) | 0.5 | 0.67 | 1.0 | 1.33 | 2.0 |
|---|---|---|---|---|---|
| Phase: correlation / share of the amplitude | 0.25 / 0.09 | 0.86 / 0.64 | 0.89 / 0.73 | 0.84 / 0.69 | 0.72 / 0.56 |
| Group: correlation / share of the amplitude | 0.19 / 0.06 | 0.54 / 0.27 | 0.75 / 0.42 | 0.73 / 0.49 | – |

*SWANT 4.1.0; the shortest group period is 0.53 s. Script for the phase velocities: `examples/methods/maps`.*

**What follows.** From 0.67 to 2 s the phase-velocity maps can be interpreted. At 0.5 s most values were rejected and the paths avoid the slow basin, so the map shows nothing of the truth. Figure: [Maps of phase and group velocity](../tutorial/velocity_maps.md#compared-with-the-true-maps).

## Travel times of waves

**Data.** Correlations of the same stations, with travel times from the wave equation, over two round bodies in which Vs is 15 % lower from the surface to 0.8 km.

**What was done.** The same measurements were inverted twice, with the travel times of rays and of waves.

| Mean change of Vs (%) at depth (km) | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|
| Truth | −15 | −15 | −15 | bottom | 0 | 0 |
| 1.5 km body, rays | −15.0 | −10.9 | −6.0 | −2.5 | −0.2 | +2.8 |
| 1.5 km body, waves | −17.0 | −14.9 | −10.6 | −6.7 | −4.5 | −1.6 |
| 3 km body, rays | −16.0 | −15.2 | −12.0 | −7.2 | −3.6 | +1.5 |
| 3 km body, waves | −15.9 | −15.7 | −12.6 | −8.2 | −5.2 | −0.9 |

*SWANT 4.0.0. Script: `examples/methods/waves`.*

**What follows.** For a body about as small as the wavelength, waves recover more of the true change at 0.4–0.6 km. Below the body the model with waves stays slow for longer. For the larger body the two agree. Figure: [Travel times of waves](../tutorial/wave_travel_times.md#compared-with-the-true-model).

## Two complete arrays

**Data.** 100 stations over an area, and 81 stations along a line. Part 1: 48 h of records over flat layers. Part 2: correlations from theory through the structures, with the first higher mode.

| | Areal array | Line |
|---|---|---|
| Correlations against theory, 1.5–4.5 Hz | r 0.995 | r 0.990 |
| Correlations against theory, 0.4–1.2 Hz | r 0.66 | r 0.64 |
| Phase velocity, median error, part 1 / part 2 | 0.17 % / 0.12 % | 0.19 % / 0.21 % |
| Group velocity, median error, part 1 / part 2 | 1.0 % / 0.6 % | 1.1 % / 0.8 % |
| Model, correlation at 0 / 0.5 / 1.5 km | 0.91 / 0.65 / 0.63 | 0.96 / 0.72 / 0.79 |
| Model, share of the amplitude at 0 / 0.5 / 1.5 km | 0.84 / 0.42 / 0.31 | 1.00 / 1.12 / 0.88 |

*SWANT 4.0.0. Scripts: `examples/workflows/areal`, `examples/workflows/line`.*

**What follows.** The velocities are accurate where the noise sources are far away compared with the wavelength. Below the areal array all structures are found; below the line the pluton is not. Figures: [Areal arrays](../tutorial/areal.md#compared-with-the-true-model), [Lines](../tutorial/line.md#compared-with-the-true-model).

## Corrections and tests

| Page | Compared with | Result |
|---|---|---|
| [Reference curve](../howto/reference.md#compared-with-the-true-velocities) | true velocities | median error 0.59 % with the F-J curve, 0.53 % with a 1-D model; a wrong curve costs a third of the values |
| [Noise from one side](../howto/noise_direction.md#compared-with-the-true-velocities) | true velocities | error by azimuth on short paths halved, −1.05 to +0.57 % before, −0.67 to +0.16 % after |
| [Source inside the array](../howto/noise_sources.md#compared-with-a-known-source) | true position | found 0.27 km away, wavelength 3.5 km |
| [Smoothing weight](../howto/smoothing_weight.md#compared-with-the-true-model) | true model | the default 0.15 is closer to the truth than 0.02 or 1 |
| [Averaging kernels](../howto/averaging_kernels.md#compared-with-the-true-model) | averaged true model | within 3 % at 0.4 and 1 km, 5 % too fast at 2 km |
| [Correlations from files](../tutorial/existing_correlations.md#compared-with-the-true-velocities) | true velocities | 0.6 % with the right convention, 13 % with a wrong one |

*SWANT 4.0.0.*

## Single steps against exact solutions and other programs

These comparisons test one calculation at a time. They run with the test suite of the repository or are described on the method pages.

| Calculation | Compared with | Difference |
|---|---|---|
| Rayleigh phase and group velocity of layered ground | `surfdisp96` of DSurfTomo, 40 random models | none, to the last digit |
| Sensitivity of Rayleigh velocities to depth | DSurfTomo | up to 0.1 % |
| Love velocity in ground with Vsh ≠ Vsv | independent finite elements | up to 0.008 % |
| Travel times of waves on a uniform map | exact solution | up to 0.0014 periods |
| Attenuation: velocities after the correction with `inv.qs` | velocities without attenuation | up to 0.2 %, where the effect is up to 9 % |

Methods: [inversion](../methods/6_inversion.md), [joint inversion](../methods/6b_joint_inversion.md).
