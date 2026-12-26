# Synthetic data against the truth

[中文](synthetic.zh.md) | English

The data are computed for a known model and processed like measured ones. All comparisons can be repeated with the scripts in `examples/`.

Unless a section says otherwise, the data are one day of records at 10 Hz from 36 stations over 11 × 11 km, above flat layers with a basin, a fault zone and a buried pluton ([the true model](../quickstart.md#the-true-model)), processed with the settings that `swant init` suggests. **Correlation** compares the pattern with the truth, and **share of the amplitude** the strength of the anomalies; both are 1 for a perfect result.

## Velocity maps

`swant maps` after `swant disp`, against maps computed from the true model.

![True and recovered phase-velocity maps and their resolution](../../examples/methods/maps/figures/maps.png)

*(a–c) True phase velocity. (d–f) Recovered. (g–i) Resolution.*

![Recovery of the maps against period](figures/period_maps.png)

*Correlation with the true maps (a) and share of their amplitude (b), for phase and group velocities. SWANT 4.1.0, `examples/methods/maps`.*

**What follows.** From 0.67 to 2 s the phase-velocity maps can be interpreted; those of group velocity are weaker. At 0.5 s most values were rejected and the paths avoid the slow basin, so neither map shows anything of the truth. How the maps are made: [Maps of phase and group velocity](../tutorial/velocity_maps.md).

## Vs and Vsh

Rayleigh waves give Vs, Love waves Vsh. In this model the two are the same, so both results are compared with one truth.

![True Vs and Vs from Rayleigh waves](../../examples/quick/figures/quick_maps.png)

*Rayleigh waves: (a–c) true Vs perturbation, (d–f) recovered; dashed: the true outlines.*

![True Vsh and Vsh from Love waves](../../examples/methods/love/figures/love_maps.png)

*Love waves: the same for Vsh.*

![Recovery against depth for four arrays and waves](figures/recovery.png)

*Correlation (a) and share of the amplitude (b) against depth: the two results above, and those of the [larger arrays](#larger-arrays) below. SWANT 4.1.0 (36 stations) and 4.0.0 (the others); `examples/quick`, `examples/methods/love`, `examples/workflows`.*

**What follows.** The structures are in place, their edges are blurred and their strength is reduced. Love waves are the better data near the surface and the weaker ones below 0.4 km. How the models are made: [Rayleigh waves](../tutorial/rayleigh.md), [Love waves](../tutorial/love.md).

## Radial anisotropy

**Data.** Correlations of the same 36 stations from theory, 2 % noise. Vsh is 10 % higher than Vsv in one area and 10 % lower in another, from the surface to 1 km. `cc`, `disp` and `inv` for each wave, then `swant joint`.

![True and recovered Vsh/Vsv](../../examples/methods/joint/figures/joint_maps.png)

*(a–c) True Vsh/Vsv. (d–f) Recovered; dashed: the true outlines.*

![Misfit, and Vsh/Vsv against depth](../../examples/methods/joint/figures/joint.png)

*(a) Misfit of the travel times. (b) Vsh/Vsv against depth, medians of the two areas and of the rest. SWANT 4.0.0, `examples/methods/joint`.*

**What follows.** Both areas are found with nearly the right strength down to 0.3 km. The +10 % is lost below 0.5 km, and the −10 % continues below its true base. Where nothing is anisotropic the ratio still departs from 1 by up to 0.03. How the model is made: [Joint inversion](../tutorial/joint.md).

## Options of the inversion

### Group velocities

The records of the first sections, inverted with `inv.data: phase`, `group` and `both`.

![Recovery with phase velocities, group velocities and both](../../examples/methods/group_velocity/figures/group_velocity.png)

*Correlation (a) and share of the amplitude (b) against depth. SWANT 4.0.0, `examples/methods/group_velocity`.*

**What follows.** Group velocities alone do worse than phase velocities at every depth. Both together are about as good as phase velocities alone. Maps of the three models: [Group velocities](../tutorial/group_velocity.md#compared-with-the-true-model).

### Travel times of waves

**Data.** Correlations of the same stations, with travel times from the wave equation, over two round bodies in which Vs is 15 % lower from the surface to 0.8 km. The same measurements were inverted with the travel times of rays and of waves.

![True model, models with rays and with waves](../../examples/methods/waves/figures/waves_maps.png)

*Vs perturbation at 0.4 km: true (a), with rays (b), with waves (c).*

![Delays, and the velocity change in the bodies](../../examples/methods/waves/figures/waves.png)

*(a) Delay of the wave behind a body as a share of the delay along the ray. (b, c) Mean change of Vs in each body against depth. SWANT 4.0.0, `examples/methods/waves`.*

**What follows.** In the body about as small as the wavelength, waves recover more of the true change at 0.4–0.6 km. Below the body the model with waves stays slow for longer. For the larger body the two agree. When to use them: [Travel times of waves](../tutorial/wave_travel_times.md).

## Larger arrays

Each example has two parts. Part 1: 48 h of records over flat layers, for the correlations and the velocities. Part 2: correlations from theory through the structures, with the first higher mode, for the velocities and the model.

### Areal array

![Measured against true dispersion, areal array](../../examples/workflows/areal/figures/4_dispersion.png)

*100 stations. (a, b) Part 1: velocities of every pair and the true fundamental mode. (c, d) Part 2: measured against true.*

![True and recovered model, areal array](../../examples/workflows/areal/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation, and the recovered checkerboard, at three depths. SWANT 4.0.0, `examples/workflows/areal`.*

**What follows.** The median error of the phase velocities is 0.17 % in part 1 and 0.12 % in part 2, that of the group velocities 1.0 % and 0.6 %. All structures are found, with 0.8 of their strength at the surface and less than half from 0.5 to 1.5 km. The correlations agree with theory at 1.5–4.5 Hz (r 0.995) and less well at 0.4–1.2 Hz (r 0.66), where the noise sources are not far away compared with the wavelength. More figures: [Areal arrays](../tutorial/areal.md#compared-with-the-true-model).

### Line

![True and recovered section](../../examples/workflows/line/figures/5_inversion.png)

*81 stations along a line, part 2: (a) true section, (b) recovered, (c) recovered checkerboard. SWANT 4.0.0, `examples/workflows/line`.*

**What follows.** The median error of the phase velocities is 0.19 % in part 1 and 0.21 % in part 2, that of the group velocities 1.1 % and 0.8 %. The basin and the fault zone are recovered, the pluton at 0.6–1.6 km is not. More figures: [Lines](../tutorial/line.md#compared-with-the-true-model).

## Checks, corrections and tests

Each page compares its method with the truth; click a picture for it. SWANT 4.0.0.

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} Reference curve
:img-top: ../figures/gallery/reference.png
:img-alt: Reference curve
:link: ../howto/reference
:link-type: doc

Median error 0.59 % with the F-J curve, 0.53 % with a 1-D model; a wrong curve costs a third of the values
:::

:::{grid-item-card} Source inside the array
:img-top: ../figures/gallery/noise_sources.png
:img-alt: Source inside the array
:link: ../howto/noise_sources
:link-type: doc

Found 0.27 km from its true place; the wavelength is 3.5 km
:::

:::{grid-item-card} Noise from one side
:img-top: ../figures/gallery/noise_direction.png
:img-alt: Noise from one side
:link: ../howto/noise_direction
:link-type: doc

The correction halves the error that depends on azimuth on short paths
:::

:::{grid-item-card} Correlations from files
:img-top: ../figures/gallery/existing_correlations.png
:img-alt: Correlations from files
:link: ../tutorial/existing_correlations
:link-type: doc

Error 0.6 % with the right convention, 13 % with a wrong one
:::

:::{grid-item-card} Smoothing weight
:img-top: ../figures/gallery/smoothing.png
:img-alt: Smoothing weight
:link: ../howto/smoothing_weight
:link-type: doc

The default 0.15 is closer to the truth than 0.02 or 1
:::

:::{grid-item-card} Averaging kernels
:img-top: ../figures/gallery/resolution.png
:img-alt: Averaging kernels
:link: ../howto/averaging_kernels
:link-type: doc

The model agrees with the averaged truth to 3 % at 0.4 and 1 km; at 2 km it is 5 % too fast
:::
::::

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
