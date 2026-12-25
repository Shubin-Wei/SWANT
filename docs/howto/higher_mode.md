# Correct for the first higher mode

[中文](higher_mode.zh.md) | English

## What it does

Where the first higher mode of the Rayleigh waves arrives together with the fundamental mode, the measured phase is that of their sum. With `disp.higher_mode_model` SWANT computes this bias from the 3-D model of a first inversion and takes it off the phase velocities.

## When to use it

- The F-J spectrum shows a second ridge close to the fundamental mode, about as strong, over part of the band you invert.
- After a first complete run, since it needs a 3-D model.
- Not for Love waves, and not together with `disp.direction_correction` or `data.topography`: SWANT refuses these.

## How to run it

Copy the model of the first inversion out of `output_dir`, name the copy in the configuration, then measure and invert again:

```bash
cp output/4_inv/data/vs_model.csv first_model.csv
```

```yaml
disp:
  higher_mode_model: first_model.csv
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

## What to look at

- `3_disp/log.txt`: at which frequencies the higher mode was found (only these are corrected), how many values were left as they were, and a warning where the model misses the velocities of too many paths.
- `mode_delay` in `measurements.h5` is the time taken off each value (s; NaN: not corrected), and `mode_strength` the strength of the higher mode over the fundamental one.
- The models before and after, side by side. Read the changes with the checkerboard in mind.

## Limits

`disp.higher_mode_model` ([section 5](../methods/5_dispersion.md)) takes the bias off the phase velocities, but does not restore structures smaller than that length. On a synthetic line whose higher mode varies in strength, the correlation of the inverted with the true anomalies rose from 0.55 to 0.71 at 0.75 km depth and from 0.46 to 0.71 at 1 km, while the false high at 2 km below the pluton grew from 13 to 19 %. With the true phase velocities in place of the same values it is still 10 %: a single line resolves depth no better in this band. Most of the rest comes from the errors left at 0.8 Hz and below (12 % with the true values there only). On the areal array the anomalies became stronger (slope 0.43 → 0.48 at 0.4 km), but the correlation at 0.75–1.5 km fell by 0.04–0.06. Group velocities are not corrected.

The errors of the phase velocities before and after are in [methods section 5](../methods/5_dispersion.md#first-higher-mode-phase-only): on a synthetic line −1.3 to −3.0 % became −0.2 to −0.7 % at 0.8–1.1 Hz.

## See also

- Principle: [methods section 5](../methods/5_dispersion.md#first-higher-mode-phase-only)
- When two modes cannot be told apart: [Limits](../limits.md#higher-modes)
- Settings: [Parameters](../parameters.md#disp-step-3)
