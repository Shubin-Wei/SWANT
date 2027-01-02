# 5. Inversion for Vs

[中文](inversion.zh.md) | English

`swant inv` inverts the phase travel times of all pairs and periods together for the shear velocity (Vs) on a three-dimensional grid.

```bash
swant inv -c yellowstone.yaml
```

Here it uses 19,641 travel times at seven periods. The grid, the depths and the starting model are derived from the data. `inv.weight` controls the smoothness: with the default of 0.15 this model shows patches narrower than the station spacing, so 0.5 was set ([how to choose it](resolution.md#smoothing-weight)). The model is in `output/4_inv/data/vs_model.csv` and `vs_model.nc`.

## Checking the fit

![Starting model and final models](../figures/regional/vs_model_1d.svg)

*Starting model (dashed), the final model below each place (coloured) and its median (black).*

![Travel-time residuals before and after the inversion](../figures/regional/residuals.svg)

*Travel-time residuals of the starting and the final model.*

The residuals should be centred on zero and become smaller. Here their standard deviation falls from 2.3 to 1.1 s, about 1 % of the travel time. The summary in `log.txt` should say `converged`; if it does not, raise `inv.iterations` and run the command again. It also lists how many nodes reach the limits of Vs. If there are many, lower `inv.vs_min_kms` or raise `inv.vs_max_kms`.

![Paths at three periods](../figures/regional/paths.svg)

*Paths at three periods, at most 2000 each, and the stations (red).*

![Sensitivity of the data along the sections](../figures/regional/coverage.svg)

*Sensitivity of the travel times to Vs along the two sections (derivative weight sum). Dark: well covered.*

Where the coverage is low, the model follows the starting model and the smoothing, not the data.

## The model

![Vs at six depths](../figures/regional/slices.svg)

*Vs at six depths. Each map has its own colour scale.*

At the surface the slow areas in the south-east are the sedimentary basins of Wyoming. The slow area at 44.4° N, 110.5° W, strongest at 10–15 km, lies below the Yellowstone caldera. From 30 km down the slow area extends to the south-west, below the Snake River Plain.

![Vertical sections of Vs](../figures/regional/sections.svg)

*Vs along the two sections.*

![Vertical sections of the change of Vs](../figures/regional/sections_change.svg)

*The same sections as the difference from the mean Vs of each depth.*

:::{note}
The shortest waves are 20 km long, so Vs above about 7–10 km is only known as an average. `log.txt` gives this depth.
:::

[Resolution and errors](resolution.md) shows which structures can be interpreted. The rest of this page covers other ways to invert the same measurements.

## Velocity maps

`swant maps` inverts the travel times of each period for a map of the phase or group velocity. Use the maps to check the measurements before the inversion for depth, or as input for other programs.

```bash
swant maps -c my.yaml           # after swant disp
```

![Phase-velocity maps at three periods](../figures/features/velocity_maps.svg)

*Phase velocity at 0.5, 1 and 2 s above a [basin and a fault zone](../examples/basin_fault.md).*

Maps of neighbouring periods should look alike. A period that differs from its neighbours has a problem in its measurements.

`output/5_maps/data/` holds the maps with their resolution length and random error (`sigma_kms`). The error comes from the scatter of the travel times and does not include the effect of smoothing. For a line, the figure shows the velocity along the line against period.

:::{note}
Few paths cross a very slow basin, because the fastest path goes around it. Its velocity comes out too high.
:::

## Two-step inversion

The two-step method takes these velocity maps and inverts the curve at every grid point for a profile of Vs. Use it to compare with published models that were made this way. It is for areal arrays.

```bash
swant maps -c my.yaml           # after swant disp
swant twostep -c my.yaml
```

![Vs at three depths from the two-step inversion](../figures/features/twostep.svg)

*Vs at 0.4, 0.6 and 1 km from the two-step inversion of the same example.*

The model in `output/5_twostep/data/vs_model.csv` has the same format as that of `swant inv`. Points outside the array or with fewer than three periods stay empty.

:::{note}
Here the maps and the profiles are smoothed separately, which weakens small structures. Near the surface the result has more noise than that of `swant inv`, because each point is inverted on its own. Where few travel times exist at long periods, the deep part is unreliable too.
:::

## Group velocities

`swant disp` measures phase and group velocities; the inversion uses the phase velocities. Group velocities need no count of cycles, so an inaccurate reference curve affects them less: it only limits the times at which the arrival is searched (`disp.group_window`). Where no reference can be found at all, use a one-dimensional model instead ([Reference curve](dispersion.md#reference-curve)).

```yaml
inv:
  data: group                   # phase, group or both
```

```bash
swant inv -c my.yaml
```

`output/4_inv/data/residuals.csv` lists the residuals of both kinds at each period.

:::{note}
Phase velocities are more accurate and reach greater depth. Group velocities are measured only on paths of three wavelengths or more (`disp.group_min_wavelengths`), so the longest periods are lost. In the [dense array](../examples/basin_fault.md) the group velocities end at 2 s, the phase velocities at 3 s, and below 1 km the model from group velocities alone is 15–35 % too slow.
:::

## Structures as small as the wavelength

By default travel times follow rays. A real wave heals behind a small body, so its delay is smaller than that of a ray, and the body comes out too weak. With this setting, SWANT solves the wave equation on the velocity map of each period:

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

Invert with rays first. Then copy the measurements to the new output folder, and run with a copy of the configuration that has the settings above:

```bash
mkdir -p output_waves
cp -r output/{1_clean,2_cc,3_disp} output_waves/
swant inv -c waves.yaml
```

![True model, model with rays and model with waves](../figures/features/wave_travel_times.svg)

*Change of Vs at 0.4 km: true, with rays, with waves. Circles: the two true bodies, 1.5 and 3 km wide and 15 % slower. The small one is as wide as the wavelength.*

Use it for structures up to about two wavelengths wide. For larger ones both give the same, and rays are faster.

:::{note}
- Put about four grid nodes across the smallest structure (`inv.grid_km`).
- A wrong count of cycles does not show in the residuals with waves. Check the reference curve first.
- 100 stations on 81 × 81 nodes need up to 17 GB of memory. The setting cannot be combined with `data.topography`; group velocities always follow rays.
:::

## Attenuation

In ground that absorbs energy, high frequencies travel slightly faster than low ones. Given the quality factor Q of S waves, SWANT takes this part out of the velocities:

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]    # [depth in km, Q of S waves], or one number
  qs_reference_hz: 1                    # Hz, the frequency at which the resulting Vs holds
```

Use it for a wide band on loose ground, and to compare Vs with well logs or laboratory tests, which work at much higher frequencies. From 0.5 to 5 Hz the effect on the phase velocity is about 4.5 % for Q = 20 and 1 % for Q = 80.

:::{note}
SWANT does not measure Q; take it from other work in your area. `swant maps` and the reference curve do not use it.
:::

The equations are in the manual, [Inversion for Vs](../manual/6_inversion.md).
