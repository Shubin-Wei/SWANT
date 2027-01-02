# 4. Dispersion

[中文](dispersion.zh.md) | English

`swant disp` measures the phase and the group velocity of each pair against period.

```bash
swant disp -c yellowstone.yaml
```

The run accepts 95,000 phase velocities of 4018 pairs and writes them to `output/3_disp/data/dispersion.csv`. The band was limited to 6.7–50 s in the configuration: at shorter periods other waves are as strong as the direct surface wave, and at longer periods few pairs are long enough.

## Reference curve

The phase repeats every cycle. The reference curve, taken from the frequency–Bessel (F-J) spectrum of the whole array, decides how many cycles lie between two stations.

![Array spectrum with the reference curve](../figures/regional/fj_reference.svg)

*F-J spectrum of the array and the reference curve (black). The horizontal axis is the period where the middle of the band is below 1 Hz; above, it is the frequency, and the curve runs the other way.*

Check this figure first (`output/3_disp/figures/fj_reference.png`); it is drawn before the pairs are measured. The curve has to follow the fundamental mode, normally the lowest continuous ridge. If it does not, stop the command and correct the curve.

**The curve leaves the ridge at the end of the band.** Limit the band of the picks:

```yaml
disp:
  fj_band_hz: [0.4, 2.0]                # Hz
```

**The curve follows a wrong ridge.** Give one or a few points near the right one:

```yaml
disp:
  fj_points: [[0.5, 2.4], [1.0, 1.6]]   # [Hz, km/s]
```

**The ridge is cut off at the top or at the bottom.** Widen `data.velocity_range_kms`.

**There is no clear ridge.** Use a one-dimensional Vs model, or a phase-velocity curve (`reference: file`), from another source:

```yaml
disp:
  reference: model
  reference_file: reference_model.csv   # columns depth_km, vs_kms
```

Then run `swant disp` again. The file formats are described in [Input files](../files.md#reference-files-for-swant-disp).

:::{note}
The reference may be wrong by up to 10 % (`disp.reference_error`). Signs of a larger error in `log.txt` are many values rejected as `cycle ambiguous`, a disagreement with the group velocities, and travel times that do not agree with the sum of two legs through a station in between. The absence of these messages does not prove that the reference is right.
:::

## Checking the curves

![Measurement of one pair](../figures/regional/pair.svg)

*Top: correlation of one pair. Left: group velocity. Right: phase velocity, one of several parallel branches that differ by whole cycles.*

![Dispersion curves of all pairs](../figures/regional/dispersion.svg)

*Group velocity (left) and phase velocity (right) of all pairs (grey), with the median and one standard deviation (black). Red: the reference.*

The phase velocities should form one bundle around the reference curve. A second, parallel bundle means wrong cycle counts.

:::{note}
`log.txt` ends with the number of rejected values for each [reason](../files.md#why-a-value-was-rejected). Most are rejected because the stations are less than two wavelengths apart.
:::

## Reference for parts of an array

Use a local reference where one part of the array stands on rock and another on thick sediments.

For a **line** of stations this is the default: each pair has the reference of its own part of the line. Check it in `fj_reference_local.png`.

For an **areal array** set the diameter of the moving subarrays, in wavelengths:

```yaml
disp:
  fj_areal_window_wavelengths: 4
```

`fj_local_maps.png` then shows the reference velocity at each place. This helps where the fundamental mode is the strongest ridge. Where a higher mode is equally strong, the local curves can follow the higher mode.

A three-dimensional Vs model can also be the reference. Give a table with the columns `lon,lat,depth_km,vs_kms`, such as the `vs_model.csv` of an earlier inversion, as `disp.reference_file` with `reference: model`.

## Noise from one side

If most of the noise comes from one side, the measured phase velocity depends on the azimuth of the path. This correction estimates the distribution of the noise from the correlations and removes its effect.

```yaml
disp:
  direction_correction: true
```

![Energy of the noise by azimuth, and velocity errors before and after the correction](../figures/features/noise_direction.svg)

*Synthetic records with noise mostly from 240°. Left: energy of the noise by azimuth, true (colours) and estimated (line). Right: median error of the phase velocity on paths of 2–3 wavelengths, before and after the correction.*

In this example the median error ranges from −1.2 to +0.6 % without and from −0.7 to +0.2 % with the correction. Paths longer than about 4.5 wavelengths hardly need it.

:::{note}
The correction is for Rayleigh waves and areal arrays. It assumes distant noise; for sources near the array see [`swant sources`](correlation.md#noise-sources-near-the-array). It cannot be combined with the correction for the first higher mode.
:::

## First higher mode

Where the first higher mode arrives together with the fundamental mode, for example on soft sediments, the measured phase velocity can be off by 1–3 %. SWANT does not detect this by itself.

To test it, give the model of a first inversion and measure again:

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

![F-J spectrum with a strong first higher mode](../figures/features/higher_mode.svg)

*F-J spectrum of 100 stations on a synthetic model. Above the fundamental mode lies the ridge of the first higher mode.*

`output/3_disp/log.txt` lists the frequencies at which a higher mode was found; only these are corrected. Compare the velocities before and after the correction, especially near the lowest frequency.

:::{note}
The correction depends on the first model. It does not help if the reference curve itself follows the higher mode. It is for Rayleigh waves and cannot be combined with `data.topography`.
:::

## Topography

On steep ground the path along the surface is longer than the distance on the map, and the velocity comes out too low. With a grid of elevations, SWANT measures along the ground. Use it where slopes exceed about 0.1 (6°) over much of the array.

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

Run `swant disp` and `swant inv` again. The grid must contain all stations and extend about two of the longest wavelengths beyond them.

:::{note}
Surface waves follow relief that is longer than about three wavelengths. `log.txt` names the frequencies below which the correction is unreliable. Depths of the model then count from the smoothed ground.
:::
