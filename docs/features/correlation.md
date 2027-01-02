# Cross-correlation

[中文](correlation.zh.md) | English

## Direction of the noise

`swant cc` draws the direction and the slowness of the noise for every areal array (`output/2_cc/figures/noise_direction.png`). Use the figure to see whether the noise comes from enough directions, and at which periods there are surface waves.

![Energy of the noise against direction and slowness](../figures/regional/noise_direction.svg)

*Energy of the noise against the direction it comes from and slowness. 92 stations, three months.*

- **A ring** at the slowness of surface waves: the noise comes from many directions. The ring may be stronger on one side.
- **A short arc:** nearly all noise comes from one side. Correct the phase velocities for it ([Noise from one side](dispersion.md#noise-from-one-side)).
- **A spot near the centre:** steep body waves, or a signal that is the same at all stations. Leave this band out of the measurement.
- **No ring:** the stations are too far apart for this band, or there are no surface waves in it.

## Noise sources near the array

Use `swant sources` when arrivals appear between the two branches of the V in the correlations. Factories, roads and waterfalls near the array cause them. The command finds the positions of such sources and lists the pairs of stations they disturb.

```bash
swant sources -c my.yaml        # after swant disp; Rayleigh waves of areal arrays
```

![Map of how well a source at each point explains the correlations](../figures/features/noise_sources.svg)

*How well a source at each point explains the correlations of a synthetic array, relative to the best point. Star: the source found, 0.27 km from its true position; the wavelength is 3.5 km.*

The results are in `output/5_sources/data/`. `sources.csv` contains the positions, and `affected_paths.csv` the pairs on which the wave of a source arrives before the direct wave.

What to do with a source:

- If it was active only part of the time, leave these dates out (`data.start_date`, `data.end_date`), then run `swant cc` and `swant disp` again.
- Otherwise leave out the frequencies at which it was found (`inv.band_hz`).

:::{note}
A source inside the array is usually found if it contributes at least about 10 % of the energy; one beside the array is found less often. A strong scatterer can look like a source. Lines of stations are not supported, because they cannot tell one side from the other.
:::

## Spectral lines

Machines and electronics record at fixed frequencies. `swant cc` detects such lines and lists them in `log.txt` and `data/spectral_lines.csv`. If they disturb the correlations, which then show stripes at all lags, copy the list into the configuration and run the step again:

```yaml
cc:
  notch_hz: [[1.0, 0.02]]       # [frequency, half width] of each line, Hz
```

## Export to SAC

Use `swant export-sac` to process the correlations with other programs.

```bash
swant export-sac -c my.yaml -o sac              # the stacks
swant export-sac -c my.yaml -o sac_days --daily # every sub-stack (cc.substack_hours)
```

`--stations` limits the export to the pairs between the stations named. In Python, [`swant.api`](../api.md) reads the correlations directly.
