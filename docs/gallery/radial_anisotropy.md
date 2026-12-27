# Radial anisotropy

[中文](radial_anisotropy.zh.md) | English

Rayleigh waves sense mostly Vsv, Love waves Vsh. `swant joint` inverts the travel times of both for Vsv and the ratio Vsh/Vsv at every node. It comes after the inversion of each wave.

![Vsv and radial anisotropy at three depths](../figures/gallery/radial_anisotropy.svg)

*Vsv (left) and radial anisotropy (right), one row for each depth. Radial anisotropy: 200 (Vsh − Vsv)/(Vsh + Vsv), in percent; red: Vsh > Vsv, blue: Vsh < Vsv. The true model has one area of each sign, from the surface to 1 km.*

## Commands

Invert each wave on its own first, the [Love waves](love.md) in their own configuration and output folder. Then name the Love configuration in that of the Rayleigh waves:

```yaml
joint:
  love_config: love.yaml
```

```bash
swant joint   -c rayleigh.yaml
swant checker -c rayleigh.yaml --size 2 --joint
```

In both configurations `inv.data` must be `phase`, and `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` must be the same. The results are in `5_joint/` of the Rayleigh waves.

The example starts from synthetic correlations of 36 stations and takes 9 min with 8 cores:

```bash
bash examples/methods/joint/run.sh ../swant_joint 8
```

## Read the result

First ask whether the data need anisotropy. `5_joint/data/fit.csv` gives the misfit at each period for each wave alone, for one Vs for both, and for Vsv with Vsh/Vsv.

- One Vs fits about as well as each wave alone: the data do not need anisotropy.
- One Vs fits clearly worse, and Vsv with Vsh/Vsv nearly as well as each wave alone: the data need it.

## Notes

- Dividing the models of two separate inversions does not give Vsh/Vsv, because the two waves sense different depths.
- `swant joint` logs the shallowest depth that both waves constrain: λ/3 to λ/2 of the shortest Rayleigh wavelength or λ/6 to λ/4 of the shortest Love wavelength, whichever is deeper. Do not interpret Vsh/Vsv above it. When the band does not reach high enough frequencies, Vsh/Vsv there differs from 1 even in an isotropic ground, and the nodes just below can deviate by a few per cent the other way.
- Values within 3 % of 1 are not significant, nor within 6 % when Vp/Vs and density are poorly known. Noise from one narrow sector raises this to about 9 %.
- Published values: about −5 to +15 % in the crust of an old orogen ([Acevedo et al. 2022](https://doi.org/10.5194/se-13-659-2022)); on average −10 % above about 220 m and +15 % from there to 600 m in the sediments of an oil field ([Tomar et al. 2017](https://doi.org/10.1093/gji/ggw480)). Where the model goes far beyond such values, check first whether one wave has far fewer rays there (`dws_rayleigh`, `dws_love`), as near the edge of a basin; whether the value comes from another depth (`ratio_depth_centre_km`); and whether one of the waves was measured on a higher mode.
- Leave out the deepest nodes, and places that only one of the two waves crosses.
- Thin layers of different velocity also give Vsh > Vsv.

[Comparison with the true model](../validation/synthetic.md#radial-anisotropy) · [Comparison with a published model](../validation/published.md#southern-tibet-radial-anisotropy) · [Manual](../manual/6_inversion.md) · [Parameters](../parameters.md#joint-swant-joint)
