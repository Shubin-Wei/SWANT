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
- `swant joint` logs the shortest-wavelength depth limit of each wave (Rayleigh λ/3–λ/2, Love λ/6–λ/4). Do not interpret Vsh/Vsv shallower than the deeper of the two; when the high-frequency band is limited, surface nodes can show artificial anisotropy even in an isotropic medium.
- Values within 3 % of 1 are not significant, nor within 6 % when Vp/Vs and density are poorly known. Noise from one narrow sector raises this to about 9 %.
- In crustal studies radial anisotropy is typically within roughly ±10–15 %, while finely layered sediments or shales can reach stronger positive values (+20–35 % from thin-layer averaging or clay alignment). Extreme values (for example, Vsh/Vsv well below 0.8 or well above 1.4) are usually artefacts from strongly unequal ray coverage across sharp lateral velocity contrasts (such as basin–bedrock margins), depths outside the constraints of both waves (`ratio_depth_centre_km`), or mode misidentification in one wave. Check `dws_rayleigh`, `dws_love`, the separate `4_inv` models, and `fit.csv`.
- Leave out the deepest nodes, and places that only one of the two waves crosses.
- Thin layers of different velocity also give Vsh > Vsv.

[Comparison with the true model](../validation/synthetic.md#radial-anisotropy) · [Comparison with a published model](../validation/published.md#southern-tibet-radial-anisotropy) · [Manual](../manual/6_inversion.md) · [Parameters](../parameters.md#joint-swant-joint)
