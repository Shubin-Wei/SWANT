# How `swant init` chooses its suggestions

[中文](init_rules.zh.md) | English

`swant init` reads the headers of the records and the station table and suggests the settings that depend on the array. This page gives the rules, so that you can judge a suggestion. The rule is also shown on the screen next to each value.

Below, v<sub>slow</sub> and v<sub>fast</sub> are the ends of the velocity range, r<sub>max</sub> is the longest distance between two stations, and d is the median distance from a station to its nearest neighbour.

## Velocity range

**Slow end.** Take 0.9 times the shear velocity of the softest ground. Without measurements, the site class gives an estimate. The table has the lower limits of the average shear velocity in the upper 30 m (Vs30) of the NEHRP classes ([FEMA 450, 2003, §3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)):

| Site | Lower limit of Vs30 (km/s) | Slow end (km/s) |
|---|---|---|
| A, hard rock | 1.5 | 1.35 |
| B, rock | 0.76 | 0.68 |
| C, dense soil, soft rock | 0.36 | 0.32 |
| D, stiff soil | 0.18 | 0.16 |

Softer sites have no lower limit; use local measurements there. The factor 0.9 is about the ratio of the Rayleigh to the shear velocity in a uniform half-space.

**Fast end.** Crystalline rock of the upper crust has shear velocities of 3.3–3.6 km/s ([Brocher, 2005](https://doi.org/10.1785/0120050077), table 1); times 0.9 this is 3.0–3.2 km/s.

**Defaults.** Without `--velocity` the range is:

| Wave | Longest distance up to 100 km | Above 100 km |
|---|---|---|
| Rayleigh | 0.15–3.2 km/s | 2.5–4.5 km/s |
| Love | 0.15–3.5 km/s | 2.5–4.8 km/s |

Love waves can be as fast as the shear velocity of the ground below, hence no factor 0.9. Large arrays measure wavelengths above 50 km, which sense the whole crust and the upper mantle, hence the higher velocities. The limit of 100 km is a convention.

:::{important}
Always give the velocities for an array of a few kilometres on soft ground. The default range leads to frequencies far above those of the surface waves.
:::

If the ridge of the F-J spectrum ([the energy of the surface waves against period and velocity](manual/4_array_spectrum.md)) later reaches the edge of the range, widen `data.velocity_range_kms` first.

## Dates

The suggestion is the run of consecutive days with the most station-days (the sum of the stations recording on each day), counting only days with at least two stations. The first and last days of the run may have few stations. The screen lists the number of stations on each day; change `data.start_date` and `data.end_date` accordingly. Both days are included.

The numbers are estimated from the headers. The hours of valid data are known after `swant clean`.

## Sampling rate

For an areal array the suggested rate satisfies

```math
0.4\,f_s \ge \frac{2\,v_{\mathrm{fast}}}{d}\left(1+\sqrt{\ln 2/5}\right)
```

At this frequency even neighbouring stations are two wavelengths apart, so higher frequencies add no pairs to the measurements.

For a line, v<sub>fast</sub> / (2d) replaces 2 v<sub>fast</sub> / d. Above that frequency the F-J spectrum of a line is spatially aliased (Wang et al., 2019, eq. 14).

The lowest whole number that satisfies this is taken. Every sampling rate of the records must be a whole multiple of it. Where no such number exists, the lowest rate of the records is taken; if that fails too, `swant init` stops, and the records must be resampled first.

Where no rate reaches this frequency, the highest one available is taken. Raise the rate for shallow targets if the correlations are still clear at high frequencies. The cleaned data take 86400 × f<sub>s</sub> × 4 bytes per station and day.

## Frequency band

**Low end.** `cc.fmin_hz` is 2 v<sub>fast</sub> / r<sub>max</sub>, which gives the longest pair two wavelengths (Bensen et al., 2007; Luo et al., 2015), times 1 − √(ln 2/5) to leave room for the width of the filter, rounded down to 1, 1.5, 2, 3, 4, 5 or 7.5 times a power of ten. Where the longest distance exceeds 100 km, the periods end at 150 s, the usual range of regional networks.

**High end.** `cc.fmax_hz` is 0.4 times the sampling rate.

:::{tip}
Keep the long periods even if you need maps of short ones only: they fix the number of cycles of the long paths. To limit the periods of the inversion, use `inv.band_hz` instead of raising `cc.fmin_hz`.
:::

## Lag and segment length

**Largest lag.** `cc.maxlag_s` is r<sub>max</sub> / (0.6 v<sub>slow</sub>) + 4 / f<sub>min</sub>. The factor 0.6 leaves room for slow group velocities. The four periods are for the time after the direct wave, from which the noise of the signal-to-noise ratio is computed.

**Segment length.** `cc.segment_s` is the larger of 2.5 times the largest lag and 10 / f<sub>min</sub>.

Both are rounded up to the numbers above. A lower slow end makes lags and segments longer, and with them the computing time and the storage: with a longest distance of 19 km and a fast end of 3.2 km/s, a slow end of 0.15 km/s gives 300 s and 750 s, one of 0.8 km/s gives 75 s and 200 s.

## Length of the sub-stacks

A sub-stack is the average of the correlations over some hours. The differences between the sub-stacks give the error of a velocity, so each pair needs at least three. `cc.substack_hours` is 24 when most pairs recorded together for three days or more. For shorter records it is the longest time that still gives three sub-stacks, at least 1 hour.

The screen lists, for several lengths, the number of pairs with fewer than three sub-stacks and the storage. These pairs have no error estimate and are not used by default.

## Example

50 stations on rock (class B), d = 0.15 km, r<sub>max</sub> = 10 km, records at 200 Hz, target depths of 0.05–1 km.

1. **Velocity range:** 0.68–3.2 km/s.
2. **Low end:** 2 × 3.2 / 10 = 0.64 Hz, times 0.63 is 0.40 Hz: `cc.fmin_hz: 0.4`.
3. **High end:** a wave senses depths of about a third of its wavelength, so 0.05 km needs about 0.68 / (3 × 0.05) = 4.5 Hz. With some margin, `cc.fmax_hz: 10` and `clean.fs_hz: 25` are enough, less than suggested. Five days of data then take 2 GB instead of 17 GB.
4. **Lag and segment:** 10 / (0.6 × 0.68) + 4 / 0.4 = 34.5 s: `cc.maxlag_s: 40` and `cc.segment_s: 100`.
