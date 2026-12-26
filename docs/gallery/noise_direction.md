# Uneven noise

[中文](noise_direction.zh.md) | English

When most of the noise comes from one side, the measured velocity depends on the azimuth of the path. With `disp.direction_correction` SWANT estimates where the energy comes from and corrects the phase velocities. It works for Rayleigh waves and areal arrays.

![Energy of the noise by azimuth, and velocity errors before and after the correction](../figures/gallery/noise_direction.svg)

*Left: energy of the noise by the azimuth it comes from, true and estimated. Right: error of the phase velocities on paths of 2–3 wavelengths against the azimuth of the path, before and after the correction.*

## Commands

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml                  # again, two to five times as long as without
swant inv  -c my.yaml
```

Use it when [the noise direction](../tutorial/correlate.md#direction-of-the-noise) shows nearly all the energy in one or two sectors. The corrections are in `measurements.h5` as `direction_bias`.

In the example the ground is layered and the noise comes mostly from 240° (1.5 min with 8 cores):

```bash
bash examples/methods/noise_direction/run.sh ../swant_direction 8
```

| Median error on paths of 2–3 wavelengths | Lowest | Highest |
|---|---|---|
| without the correction | −1.05 % | +0.57 % |
| with the correction | −0.67 % | +0.16 % |

## Notes

- Long paths hardly need it: at 4.5–7 wavelengths the error is about 0.2 % either way.
- The noise is taken to come from far away. For a source inside or beside the array use [`swant sources`](noise_sources.md).
- A frequency needs at least 90 accepted pairs. Group velocities are not corrected.
- It cannot be used for lines, for Love waves, for correlations from one-sided files, or together with `disp.higher_mode_model`.

[Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#disp-step-3)
