# Correct for the first higher mode

[中文](higher_mode.zh.md) | English

Where the first higher mode of the Rayleigh waves arrives together with the fundamental mode, the measured phase is that of their sum. With `disp.higher_mode_model` SWANT computes this bias from the 3-D model of a first inversion and takes it off the phase velocities.

**Where it belongs:** a second `swant disp`, after a first complete run; Rayleigh waves.

## When to use it

- The F-J spectrum shows a second ridge close to the fundamental mode and about as strong, within the band you invert.
- A first run to `swant inv` is complete, since the correction needs its 3-D model.

## Run it

Copy the first model out of the output folder, name the copy in the configuration, then measure and invert again:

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

## Look at the result

- `3_disp/log.txt` lists the frequencies at which a higher mode was found; only these are corrected. It warns when the model does not fit the velocities of many paths.
- `measurements.h5` holds `mode_delay`, the time taken off each value (NaN: not corrected; `sigma` is that of the corrected c, for this delay), and `mode_strength`, the strength of the higher mode relative to the fundamental.
- Compare the models before and after, and interpret changes only where the [checkerboard](checkerboard.md) shows resolution.

## Notes

- The correction is as good as the model it comes from. Structures that the first inversion could not resolve remain in the bias.
- Group velocities are not corrected.
- It is not available for Love waves, or together with `disp.direction_correction` or `data.topography`.

## See also

- Method: [Methods 5](../methods/5_dispersion.md#first-higher-mode-phase-only)
- When two modes cannot be separated: [Assumptions and limitations](../limits.md#higher-modes)
- Settings: [Parameters](../parameters.md#disp-step-3)
