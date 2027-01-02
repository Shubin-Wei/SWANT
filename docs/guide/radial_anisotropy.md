# 6. Radial anisotropy

[中文](radial_anisotropy.zh.md) | English

Radial anisotropy is the difference between horizontally polarized (Vsh) and vertically polarized (Vsv) shear waves. Rayleigh waves sense mostly Vsv, Love waves Vsh, so both waves are measured and then inverted together with `swant joint`.

This page adds the Love waves of the same stations. On 14 cores it takes about 20 minutes, the download excluded.

## Love waves

Love waves are measured on the two horizontal channels (2 GB). They need a configuration and an output folder of their own.

```bash
swant download -o ta_horizontal --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --wave love --channel "LH[NE12]"
swant init -o love.yaml --raw ta_horizontal/waveforms --stations ta_horizontal/stations.csv \
    --response ta_horizontal/responses --out output_love --wave love
```

Set in `love.yaml` the same band and smoothing as for the Rayleigh waves, their starting model, and the depths listed in it:

```yaml
disp:
  fmin_hz: 0.02
  fmax_hz: 0.15
inv:
  weight: 0.5
  start_model_file: output/4_inv/data/start_model.csv
  depths_km: [0, 5, 10, 15, 20, 30, 40, 50, 75, 100, 150, 200]
```

Then run the steps with this file. `swant orient` checks the [orientation of the channels](cleaning.md#orientation-of-horizontal-channels).

```bash
swant clean -c love.yaml
swant orient -c love.yaml
swant cc -c love.yaml
swant disp -c love.yaml
swant inv -c love.yaml
```

![Radial and transverse correlations against distance](../figures/anisotropy/ccf_image.svg)

*Correlations of the radial (left, Rayleigh waves) and the transverse component (right, Love waves).*

![Array spectrum of the Love waves](../figures/anisotropy/fj_reference.svg)

*F-J spectrum of the Love waves and reference curve (black).*

![Dispersion curves of the Love waves](../figures/anisotropy/dispersion.svg)

*Group velocity (left) and phase velocity (right) of the Love waves.*

The run accepts 52,800 phase velocities of 2933 pairs. Love waves are about 0.3 km/s faster than Rayleigh waves at the same period.

![Vsh at six depths](../figures/anisotropy/slices.svg)

*Vsh at six depths from Love waves.*

:::{note}
At the same wavelength Love waves sense shallower ground than Rayleigh waves. Choose the band of the reference curve on the spectrum of the Love waves.
:::

## Joint inversion

`swant joint` inverts the travel times of both waves for Vsv and the ratio Vsh/Vsv. Name the configuration of the Love waves in `yellowstone.yaml`, and choose the depths of the maps:

```yaml
joint:
  love_config: love.yaml
plots:
  slice_depths_km: [10, 20, 30, 40, 50, 75]
```

```bash
swant joint -c yellowstone.yaml
```

The first question is whether the data need anisotropy. `output/5_joint/data/fit.csv` gives the misfit in three cases:

- each wave inverted alone: 1.07 % (Rayleigh) and 1.34 % (Love);
- one Vs for both waves: 1.28 % and 1.99 %;
- Vsv and Vsh/Vsv: 1.10 % and 1.27 %.

One isotropic model does not explain both waves. With anisotropy both are fitted as well as alone, so these data need it.

![Vsv and radial anisotropy at 10, 20 and 30 km](../figures/anisotropy/radial.svg)

*Vsv (top) and radial anisotropy (bottom). Red: Vsh > Vsv; blue: Vsh < Vsv.*

![Sections of Vsv and radial anisotropy](../figures/anisotropy/radial_sections.svg)

*Vsv and radial anisotropy along the two sections.*

Between 10 and 30 km Vsh is larger than Vsv nearly everywhere, by 3–7 % in the median. The same sign was found in the middle and lower crust of the western United States by Moschetti et al. (2010, [doi:10.1038/nature08951](https://doi.org/10.1038/nature08951)).

:::{warning}
Interpret radial anisotropy only where both waves constrain it. `log.txt` gives the limits. Here they are about 10 km at the top, because the shortest waves are 20 km long, and 46 km at the bottom. The blue colours at the surface and below 46 km are outside these limits. At 40 km the median is zero.
:::

:::{note}
- Dividing the models of two separate inversions does not give Vsh/Vsv, because the two waves sense different depths.
- Do not interpret values of Vsh/Vsv within about 5 % of 1; where Vp/Vs and density are poorly known, the error is larger.
- Thin layers of different velocity also give Vsh > Vsv.
- In both configurations `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` must be the same, and `inv.data` must be `phase`.
:::

[Validation](../validation.md) compares the radial anisotropy below southern Tibet with a published model.
