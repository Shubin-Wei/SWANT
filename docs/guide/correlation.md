# 3. Cross-correlation

[中文](correlation.zh.md) | English

`swant cc` correlates the noise of every pair of stations and stacks all days. The correlation contains the surface wave that travels between the two stations.

```bash
swant cc -c yellowstone.yaml
```

## Checking the correlations

![Correlations against distance](../figures/regional/ccf_waveforms.svg)

*Correlations sorted by distance. Shaded: arrival times for velocities of 2.5–4.5 km/s (`data.velocity_range_kms`).*

![Correlations against distance as an image](../figures/regional/ccf_image.svg)

*The same correlations averaged over narrow ranges of distance.*

The surface waves form a V: they arrive later with distance, at positive and at negative lags. They should lie inside the shaded area.

:::{warning}
If no V is visible, do not continue. Use more days of records or another frequency band.
:::

## Direction of the noise

![Energy of the noise against direction and slowness](../figures/regional/noise_direction.svg)

*Energy of the noise against the direction it comes from and slowness, the reciprocal of velocity.*

Surface waves form a ring, because their velocity is nearly the same in all directions. Here the ring is complete enough for the measurement between 10 and 50 s. In other data the figure can also show:

- **A short arc:** nearly all noise comes from one side. Correct the phase velocities for it ([Noise from one side](dispersion.md#noise-from-one-side)).
- **A spot near the centre:** steep body waves, or a signal that is the same at all stations. Leave this band out of the measurement.
- **No ring,** as below 5 s here: the stations are too far apart for such short waves, or there are no surface waves.

The figure is drawn for areal arrays. A line of stations cannot tell the direction.

## Days with faulty records

![Correlations of one pair against date](../figures/regional/ccf_time.svg)

*Correlations of one pair, averaged over nine days, and their stack (top). Dashed: the expected arrival times.*

The arrival times should stay the same, as here over three months. A jump points to a [clock error](#clock-errors).

`swant cc` also compares the correlations of every station and day with the stack of all other days. `output/2_cc/data/station_days.csv` gives the similarity (1: equal), and `log.txt` names the lowest values. Nothing is excluded automatically. Look at the records of the days and stations named. Leave them out with `data.exclude_stations` or a shorter period (`data.start_date`, `data.end_date`), and run `swant cc` again.

:::{note}
A low value can also be caused by weak noise on that day. An error that is present on all days, such as a wrong polarity, does not appear.
:::

## Clock errors

Use `swant clock` if the clocks of some stations may have been wrong, for example after a failure of GPS. A clock error shifts the whole correlation: the waves at positive and at negative lags move to the same side.

```bash
swant clock -c my.yaml          # after swant cc
```

![Daily correlations of three pairs, each with a station whose clock is wrong](../figures/features/clocks.svg)

*Synthetic records of 36 stations over 30 days: the correlations of three pairs for each day. From left to right, one station of the pair has a clock that drifts, one that jumps and one with a constant offset. Dashed: the arrival times with correct clocks.*

`output/5_clock/data/stations.csv` gives the offset of each station, its range and a remark in `check`: `offset`, `drift/jump`, `uneven noise` or `unmeasurable`. A positive `offset_s` means that the time stamps are early. The command changes no data: correct the records, or leave out the station or the dates.

:::{note}
Offsets are relative to the median of the array. Noise that comes mostly from one side shifts the arrivals too. Then only changes with time are reported, and the constant offset is left empty.
:::

## Noise sources near the array

Use `swant sources` when arrivals appear between the two branches of the V in the correlations. Factories, roads and waterfalls near the array cause them. The command finds the positions of such sources and lists the pairs of stations they disturb.

```bash
swant sources -c my.yaml        # after swant disp; Rayleigh waves of areal arrays
```

![Position of a noise source inside an array](../figures/features/noise_sources.svg)

*Position of a noise source inside a synthetic array. The colours show how well a source at each point explains the correlations, 1 at the best point. Star: the source found, 0.27 km from its true position; line around it: where a source would fit at least half as well. The wavelength is 3.5 km.*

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
