# Methods: principles, formulas and sources

[中文](methods.zh.md) | English

These pages say what every step computes, why, and on what it rests, one page per step. Each page begins with what the step does and how to tell a good result. The basis of every number in the configuration is in [Parameters](parameters.md), and how to run the steps in the [tutorial](tutorial.md) and in [How to use each method](howto.md).

A value that is a choice rather than a result of theory is marked "convention".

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

## 6. 3-D inversion (`swant inv`)

Periods, depths, starting model, forward calculation, the inversion and its regularization: [page 6](methods/6_inversion.md). Rayleigh and Love waves together, radial anisotropy: [page 6b](methods/6b_joint_inversion.md). Phase and group velocity maps of single periods: [page 6c](methods/6c_period_maps.md).

## 7. Resolution (`swant checker`, `swant resolution`)

Checkerboards and averaging kernels: [page 7](methods/7_resolution.md).

## How far to trust the results

- [Limits](limits.md): what the method cannot do, with the size of the effects.
- [Accuracy on synthetic data](accuracy.md): the errors of every step on the two examples.
- [What has been tested](tests.md): for each function, synthetic data, measured data, or not checked.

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
references
```
