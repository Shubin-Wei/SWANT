# The first higher mode

[中文](higher_mode.zh.md) | English

Where the first higher mode arrives together with the fundamental mode, the measured phase is that of their sum. With `disp.higher_mode_model` SWANT computes this bias from the model of a first inversion and takes it off the phase velocities.

![F-J spectrum with a strong first higher mode](../figures/gallery/higher_mode.svg)

*F-J spectrum of 100 stations. Above the ridge of the fundamental mode lies that of the first higher mode. Where the two are close and equally strong, the correction is useful.*

## Commands

After a complete first run, copy its model out of the output folder and measure again:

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

`3_disp/log.txt` lists the frequencies at which a higher mode was found; only these are corrected. When it finds none, the velocities stay as they were and nothing needs to be inverted again. `measurements.h5` holds the correction of each value (`mode_delay`) and the strength of the higher mode relative to the fundamental (`mode_strength`).

## Notes

- The correction is as good as the first model. Structures that the first inversion did not resolve remain in the bias.
- It is for phase velocities of Rayleigh waves, and cannot be combined with `disp.direction_correction` or `data.topography`.

[Assumptions](../limits.md#higher-modes) · [Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#disp-step-3)
