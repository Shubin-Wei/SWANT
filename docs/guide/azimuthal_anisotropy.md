# 7. Azimuthal anisotropy

[中文](azimuthal_anisotropy.zh.md) | English

Azimuthal anisotropy is the change of Vsv with the direction of travel. `swant azimuthal` inverts the Rayleigh waves for Vsv and, at each depth, for the strength and the fast direction of this change. It is for regional networks and needs no Love waves.

```bash
swant azimuthal -c yellowstone.yaml      # after swant inv
```

![Azimuthal anisotropy at six depths](../figures/anisotropy/azimuthal.svg)

*Azimuthal anisotropy on Vsv. The bars point in the fast direction; their length is the strength, half of the peak-to-peak variation.*

## False anisotropy

Uneven paths and velocity changes that the isotropic model does not resolve can look like anisotropy. SWANT therefore repeats the inversion with travel times computed from an isotropic model. A bar is drawn only where paths from nearly all directions cross and where the strength exceeds the 95 % level of this false signal (`output/5_azimuthal/data/depths.csv`).

- At 10–20 km only a quarter of the nodes exceed the level. This is too few for an interpretation.
- At 40 km it is 69 % and at 75 km 91 % of the nodes, with a median strength of 0.5 and 0.8 %.

:::{warning}
At 40–75 km the fast directions follow the outline of the slow area below Yellowstone. Strong velocity contrasts can leave such a pattern, and the false-signal test does not exclude it completely. Support it with an independent observation, such as shear-wave splitting, before drawing geological conclusions.
:::

:::{note}
Periods below 5 s are refused. The method was tested for regional networks only, and at short periods uneven noise produces false anisotropy of the same size.
:::

[Validation](../validation.md) compares the azimuthal anisotropy below Alaska with a published model.
