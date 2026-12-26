# Methods

[中文](methods.zh.md) | English

What every step computes, with the formulas and their sources, one page per step. How to run the steps is in the [tutorial](tutorial.md), and the settings are in [Parameters](parameters.md). A value marked "convention" is a choice that does not follow from theory.

## 1. Why correlations of noise give surface waves

The relation between a noise correlation and the Green's function, and when it holds: [page 1](methods/1_principle.md).

## 2. Cleaning the records (`swant clean`)

Matching of stations, gaps, instrument response, decimation: [page 2](methods/2_cleaning.md).

## 3. Cross-correlation and stack (`swant cc`)

Segments, whitening, sub-stacks, robust stack, spectral lines, noise direction, correlations read from files: [page 3](methods/3_correlation.md). Noise sources inside or beside the array: [page 3b](methods/3b_noise_sources.md).

## 4. Reference curve (`swant disp`, part 1)

The F-J spectrum, picking its fundamental mode, local references along a line, models as reference: [page 4](methods/4_reference.md).

## 5. Two-station phase and group velocities (`swant disp`, part 2)

Filters, group arrival, phase, cycle count, error, quality control, correction for uneven noise: [page 5](methods/5_dispersion.md). Love waves: [page 5b](methods/5b_love_waves.md).

## 6. Inversion (`swant inv`, `swant joint`, `swant maps`)

3-D Vs or Vsh from one wave: periods, depths, starting model, forward calculation, the inversion and its regularization: [page 6](methods/6_inversion.md). Rayleigh and Love waves together, radial anisotropy: [page 6b](methods/6b_joint_inversion.md). Phase and group velocity maps of single periods: [page 6c](methods/6c_period_maps.md).

## 7. Resolution (`swant checker`, `swant resolution`)

Checkerboards and averaging kernels: [page 7](methods/7_resolution.md).

## Assumptions

What the results rest on, and how a departure shows: [Assumptions and limitations](limits.md).

## References

The publications cited: [References](references.md).

```{toctree}
:hidden:

methods/1_principle
methods/2_cleaning
methods/3_correlation
methods/3b_noise_sources
methods/4_reference
methods/5_dispersion
methods/5b_love_waves
methods/6_inversion
methods/6b_joint_inversion
methods/6c_period_maps
methods/7_resolution
```
