# Correct for noise from one side

[中文](noise_direction.zh.md) | English

When most of the noise comes from one side, some paths are measured too fast and others too slow. For an areal array SWANT can estimate where the energy comes from and take the resulting bias off the phase velocities.

**Where it belongs:** `swant disp`, after a look at the noise direction that `swant cc` draws; Rayleigh waves, areal arrays.

## When to use it

- You have an areal array and Rayleigh waves.
- In `2_cc/figures/noise_direction.png` nearly all the energy lies in one or two sectors.

Where the energy is uneven but changes gradually around the ring, the bias is small and no correction is needed. For a strong source inside or beside the array, use [`swant sources`](noise_sources.md) instead.

## Run it

Keep a copy of the first `3_disp`, switch the correction on and measure again:

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`swant disp` takes two to five times as long as without the correction.

## Look at the result

- `3_disp/figures/phase_curves.png`: compare the median and the spread of the curves with those of the first run.
- `measurements.h5`: `direction_bias` is what was taken off each value, and `noise_energy` the estimated energy by azimuth. Its peak should agree with `noise_direction.png`.
- `rejections.png`: values under `source_direction` belong to paths along which the direct wave is not the main arrival.

## Compared with the true velocities

In the example the ground has flat layers only, so that the direction of a path changes nothing but the noise it sees. The noise comes from far away, mostly from 240°, in a peak 25° wide (one standard deviation) over a floor of a fifth of its height (1.5 min on 8 cores):

```bash
bash examples/methods/noise_direction/run.sh ../swant_direction 8
```

![Energy of the noise by azimuth; errors of the phase velocities by azimuth of the path, before and after the correction](../../examples/methods/noise_direction/figures/noise_direction.png)

*(a) Energy by the azimuth it comes from, 1: the mean; blue: the estimate of `swant disp`. (b, c) Error of the phase velocities against the azimuth of the path, median and 16–84 %, for short and for long paths. Dotted line: the azimuth the noise comes from.*

| Paths | Median error by azimuth, before | After the correction |
|---|---|---|
| 2–3 wavelengths | −1.05 to +0.57 % | −0.67 to +0.16 % |
| 4.5–7 wavelengths | about 0.2 % | about 0.2 % |

*SWANT 4.0.0.*

The sign of the error depends on the azimuth of the path, so on a map it would look like structure or anisotropy. The correction takes about half of it off the short paths; long paths hardly need it.

## Notes

- The correction assumes distant noise, arriving as plane waves. It does not describe sources inside or near the array.
- A frequency needs at least 90 accepted pairs.
- Strong higher modes or strong lateral variation leave part of the bias.
- Group velocities are not corrected.
- It is not available for line arrays, for Love waves, for correlations read from [one-sided files](../files.md#correlations-computed-elsewhere), or together with `disp.higher_mode_model`.

## See also

- [Background: uneven noise](../basics/4_uneven_noise.md)
- Method: [Methods 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only)
- Settings: [Parameters](../parameters.md#disp-step-3)
