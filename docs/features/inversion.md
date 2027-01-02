# Inversion

[中文](inversion.zh.md) | English

`swant inv` inverts the phase travel times of all periods and pairs together for Vs in three dimensions. The [tutorials](../tutorials/regional.md#inversion) show its figures. This page covers the other ways to invert the same measurements.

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
Phase velocities are more accurate and reach greater depth. Group velocities are measured only on paths of three wavelengths or more (`disp.group_min_wavelengths`), so the longest periods are lost. In the [dense array](../tutorials/dense.md) the group velocities end at 2 s, the phase velocities at 3 s, and below 1 km the model from group velocities alone is 15–35 % too slow.
:::

## Two-step inversion

The two-step method first makes a velocity map for each period, then inverts the curve at every grid point for a profile of Vs. Use it to compare with published models that were made this way. It is for areal arrays.

```bash
swant maps -c my.yaml           # after swant disp
swant twostep -c my.yaml
```

![Vs at six depths from the two-step inversion](../figures/features/twostep.svg)

*Vs of the dense array from the two-step inversion.*

The model in `output/5_twostep/data/vs_model.csv` has the same format as that of `swant inv`. Points outside the array or with fewer than three periods stay empty.

:::{note}
Here the maps and the profiles are smoothed separately, which weakens small structures. Near the surface the result has more noise than that of `swant inv`, because each point is inverted on its own. Where few travel times exist at long periods, the deep part is unreliable too.
:::

## Love waves

Love waves give Vsh, the velocity of horizontally polarized shear waves. They need a configuration and an output folder of their own:

```bash
swant init -o love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

Run `swant clean`, `swant orient`, `swant cc`, `swant disp` and `swant inv` with this file. The tutorial [Anisotropy](../tutorials/anisotropy.md) shows each step.

:::{note}
At the same wavelength Love waves sense shallower ground than Rayleigh waves. Choose the band of the reference curve on the spectrum of the Love waves.
:::

## Radial anisotropy

Rayleigh waves sense mostly Vsv, Love waves Vsh. `swant joint` inverts both for Vsv and the ratio Vsh/Vsv. Use it after the inversion of each wave:

```yaml
joint:
  love_config: love.yaml        # in the configuration of the Rayleigh waves
```

```bash
swant joint -c rayleigh.yaml
```

![Vsv and radial anisotropy at three depths](../figures/anisotropy/radial.svg)

*Vsv (left) and radial anisotropy (right) of the [example](../tutorials/anisotropy.md#radial-anisotropy).*

`output/5_joint/data/fit.csv` tells whether the data need anisotropy: one Vs for both waves then fits clearly worse than each wave alone, and Vsv with Vsh/Vsv fits nearly as well.

:::{note}
- Dividing the models of two separate inversions does not give Vsh/Vsv, because the two waves sense different depths.
- Do not interpret values of Vsh/Vsv within about 5 % of 1; where Vp/Vs and density are poorly known, the error is larger.
- Thin layers of different velocity also give Vsh > Vsv.
- In both configurations `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` must be the same, and `inv.data` must be `phase`.
:::

## Azimuthal anisotropy

`swant azimuthal` inverts the phase travel times of Rayleigh waves for the direction and the strength of fast velocity at each depth. It is for regional networks.

```bash
swant azimuthal -c my.yaml      # after swant inv
```

![Fast direction and strength at two depths](../figures/anisotropy/azimuthal.svg)

*Fast direction (bars) and strength of the [example](../tutorials/anisotropy.md#azimuthal-anisotropy).*

Velocity changes that the isotropic model does not resolve can look like anisotropy. The command computes this false signal at every point; only values above it can be interpreted.

:::{note}
Periods below 5 s are refused. The method was tested for regional networks only, and at short periods uneven noise produces false anisotropy of the same size.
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
