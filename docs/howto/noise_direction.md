# Correct for noise from one side

[中文](noise_direction.zh.md) | English

## What it does

Noise that comes mostly from one side makes some paths too fast and others too slow. On an areal array SWANT can estimate where the energy comes from and take the bias off the phase velocities of Rayleigh waves.

## When to use it

- An areal array, Rayleigh waves, and nearly all of the energy from one or two sectors in `2_cc/figures/noise_direction.png`. With a ring that is unevenly but smoothly filled the bias is small to begin with.
- Not for a strong source inside or near the array: look for it with [swant sources](noise_sources.md).
- Not available for line arrays, which do not show where the noise comes from, for Love waves, or together with `disp.higher_mode_model`.

## How to run it

Keep a copy of the first `3_disp`. Then switch the correction on in the configuration and measure again:

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`swant disp` then takes about two to five times as long.

## What to look at

- `3_disp/figures/phase_curves.png`, against that of the first run: how far the median and the spread of the curves have moved.
- `direction_bias` in `measurements.h5` is the bias taken off each value, and `noise_energy` the energy estimated for every azimuth. Compare its peaks with those of `noise_direction.png`.
- `rejections.png`: values under `source_direction` lie on paths where the direct wave no longer leads the arrival.

## Limits

Isotropic noise is assumed. Directional noise can introduce a systematic bias in phase velocities (Tsai 2009); neither branch setting corrects this bias. For areal arrays `disp.direction_correction` takes it off phase velocities ([section 5](../methods/5_dispersion.md)), assuming plane waves: sources inside or near the array are not described. It removes less where higher modes or strong lateral changes add to the correlations. A line array does not show where the noise comes from and has no correction.

- A frequency needs at least 90 accepted pairs. Group velocities are not corrected.
- With 80 % of the energy from a 45° sector, the median bias over 15° of path azimuth was 6.0 % on synthetic data and 1.4 % after the correction; with energy varying smoothly by a factor of about 4.5 it was 0.04 % at most before ([methods section 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only)).
- Vsh/Vsv from the joint inversion stays uncertain with one-sided noise, also after the correction ([what not to interpret](joint_inversion.md#what-not-to-interpret)).

## See also

- Principle: [methods section 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only)
- How `noise_direction.png` is made: [methods section 3](../methods/3_correlation.md#noise-direction)
- Settings: `disp.direction_correction`, `disp.branch` in [Parameters](../parameters.md#disp-step-3)
- Data it was tried on: [What has been tested](../tests.md)
