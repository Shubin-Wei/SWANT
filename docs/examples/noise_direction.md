# Noise from one side

[中文](noise_direction.zh.md) | English

Most of the energy comes from the south-west here. The example shows how much this shifts the phase velocities, and what `disp.direction_correction` takes back.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: correlations of 36 stations as SAC files, computed from theory | 1.5 min | 0.5 GB | 0.05 GB |

## Run it

```bash
bash examples/methods/noise_direction/run.sh /path/to/noise_direction 8
```

The ground has the layers of the [quick example](quick.md#the-true-model) without its structures, so that the direction of a path changes nothing but the noise it sees. The noise comes from far away with an energy that depends on the azimuth: a peak from 240°, 25° wide (one standard deviation), over a floor of a fifth of its height. `make_correlations.py` computes the correlations of such noise from theory. The script measures the velocities twice, without and with the correction.

## Result

![Energy of the noise by azimuth; errors of the phase velocities by azimuth of the path, before and after the correction](../../examples/methods/noise_direction/figures/noise_direction.png)

*(a) Energy by the azimuth it comes from, 1: the mean; blue: the estimate of `swant disp`, median and 16–84 % of the frequencies. (b, c) Error of the phase velocities against the azimuth of the path, median and 16–84 %, for short and for long paths. Dotted line: the azimuth the noise comes from.*

In your own data look at `2_cc/figures/noise_direction.png` for a one-sided distribution like (a).

- The sign of the error depends on the azimuth of the path (b), so on a map it would look like structure or anisotropy.
- On paths of 2–3 wavelengths the median error by azimuth is −1.05 to +0.57 % before and −0.67 to +0.16 % after the correction.
- On paths of 4.5–7 wavelengths it is about 0.2 % either way (c): long paths hardly need the correction.

## See also

- [Correct for noise from one side](../howto/noise_direction.md)
- [Methods 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only)
- [Background, chapter 4](../basics/4_uneven_noise.md)
