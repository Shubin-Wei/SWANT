# Anisotropy

[中文](anisotropy.zh.md) | English

Shear velocity depends on the direction of motion and of travel. This tutorial measures both kinds of anisotropy below the stations of the [regional network](regional.md):

- **Radial anisotropy** is the difference between horizontally polarized (Vsh) and vertically polarized (Vsv) shear waves. It needs Love waves in addition to Rayleigh waves.
- **Azimuthal anisotropy** is the change of Vsv with the direction of travel. It needs Rayleigh waves only.

Complete the regional tutorial first; the files and folders are the same. On 14 cores this page takes about 25 minutes, the download excluded.

## Love waves

Love waves are measured on the two horizontal channels (2 GB).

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

### Orientation of the horizontal channels

A turned instrument mixes Rayleigh waves into the Love waves. `swant orient` compares each station with its neighbours.

```bash
swant clean -c love.yaml
swant orient -c love.yaml
```

![Directions of the north channels](../figures/anisotropy/orientation.svg)

*Direction in which the north channel of each station points, relative to the majority of the stations.*

No station needs to be checked. The isolated station in the west has few neighbours, and its deviation is within its error. How to treat a deviation is described in [Orientation of horizontal channels](../features/data.md#orientation-of-horizontal-channels).

### Measurement and inversion

```bash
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

## Radial anisotropy

`swant joint` inverts the travel times of both waves together for Vsv and the ratio Vsh/Vsv. Name the configuration of the Love waves in `yellowstone.yaml`, and choose the depths of the maps:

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

*Vsv (left) and radial anisotropy (right). Red: Vsh > Vsv; blue: Vsh < Vsv.*

![Sections of Vsv and radial anisotropy](../figures/anisotropy/radial_sections.svg)

*Vsv and radial anisotropy along the two sections.*

Between 10 and 30 km Vsh is larger than Vsv nearly everywhere, by 3–7 % in the median. The same sign was found in the middle and lower crust of the western United States by Moschetti et al. (2010, [doi:10.1038/nature08951](https://doi.org/10.1038/nature08951)).

:::{warning}
Interpret radial anisotropy only where both waves constrain it. `log.txt` gives the limits. Here they are about 10 km at the top, because the shortest waves are 20 km long, and 46 km at the bottom. The blue colours at the surface and below 46 km are outside these limits. At 40 km the median is zero.
:::

## Azimuthal anisotropy

`swant azimuthal` inverts the Rayleigh waves for Vsv and, at each depth, for the strength and the fast direction of azimuthal anisotropy.

```bash
swant azimuthal -c yellowstone.yaml
```

![Azimuthal anisotropy at six depths](../figures/anisotropy/azimuthal.svg)

*Azimuthal anisotropy on Vsv. The bars point in the fast direction; their length is the strength, half of the peak-to-peak variation.*

Uneven paths and lateral structure can produce a false anisotropy. SWANT therefore repeats the inversion with travel times computed from an isotropic model. A bar is drawn only where paths from nearly all directions cross and where the strength exceeds the 95 % level of this false signal (`data/depths.csv`).

- At 10–20 km only a quarter of the nodes exceed the level. This is too few for an interpretation.
- At 40 km it is 69 % and at 75 km 91 % of the nodes, with a median strength of 0.5 and 0.8 %.

:::{warning}
At 40–75 km the fast directions follow the outline of the slow area below Yellowstone. Strong velocity contrasts can leave such a pattern, and the false-signal test does not exclude it completely. Support it with an independent observation, such as shear-wave splitting, before drawing geological conclusions.
:::

## Next

- [Validation](../validation.md) compares the azimuthal anisotropy below Alaska and the radial anisotropy below southern Tibet with published models.
- [Methods: inversion](../manual/6_inversion.md) explains both inversions.
