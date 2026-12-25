# Measure Love waves

[中文](love_waves.zh.md) | English

## What it does

The two horizontal channels are turned to the direction across each path, where Love waves move the ground, and their phase and group velocities are measured and inverted for Vsh. Rayleigh and Love waves are two separate runs: one configuration and one output folder each, from the same records and station table.

## When to use it

- The stations have two horizontal channels whose azimuths are known, and you want Vsh, or later the [radial anisotropy](joint_inversion.md).
- Not when the azimuths cannot be checked: a wrong azimuth mixes Rayleigh into Love waves, and the figures do not show it.

## How to run it

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c my_love.yaml
swant orient -c my_love.yaml
swant cc     -c my_love.yaml
swant disp   -c my_love.yaml
swant inv    -c my_love.yaml
```
`swant orient` names the stations whose azimuths disagree with those of the others, whose channels are exchanged, or that have a dead channel. Compare them with the field notes and correct them before going on ([Check the azimuths](azimuths.md)).

Channels: `data.horizontal_channels` gives the codes of the two channels (default `*[N1]` and `*[E2]`; `--horizontal FIRST SECOND` for others, e.g. `--horizontal "DPN" "DPE"`). Channels ending in N and E are taken as north and east. Those ending in 1 and 2 need their azimuths, from a StationXML file given with `--response` or the SAC header `cmpaz`; `swant clean` stops and names the stations without one.

If the Rayleigh waves of the array have been inverted, use their starting model and depths for `swant inv` ([methods section 6](../methods/6_inversion.md#love-waves)): copy `4_inv/data/start_model.csv` of the Rayleigh waves beside the configuration, name it in `inv.start_model_file`, and give its depths in `inv.depths_km`.

From a data centre, `swant download ... --wave love` fetches both horizontal channels with the responses that hold their azimuths.

## What to look at

The checks are those of the [tutorial](../tutorial.md), on the Love figures:

- **`2_cc`**: the figures show the transverse correlations. `stack.h5` holds them as `ccf`, and the radial ones as `ccf_rr`. Some Rayleigh energy remains at short distances. There is no `noise_direction.png`.
- **`3_disp`**: the F-J spectrum uses both components, which removes the Rayleigh waves, so its ridges are Love modes. `disp.direction_correction` is not available. Guide points, band and quality settings are chosen as in [step 3](../tutorial/3_dispersion.md), from the Love figures: Love velocities and suitable bands differ from those of Rayleigh waves.
- **`4_inv/figures/start_model.png`**: the 3-D inversion keeps much of the error left in the starting model, so look at this figure first.

## Limits

- `disp.direction_correction` is refused: with uneven noise the energy of Rayleigh waves crossing the path at an angle also enters TT, and TT alone cannot separate the two. `noise_direction.png` is not drawn: the transverse direction differs from pair to pair, and the TT correlations of an array do not form one beam.
- `swant orient` cannot see a turn of the whole array, so check how the instruments were oriented.
- Some Rayleigh energy remains on short paths: at 2 wavelengths it can shift c by up to about 0.6 % when both waves are equally strong, more where Rayleigh waves are stronger. Raise `disp.min_wavelengths` to 4 where that matters ([methods section 5b](../methods/5b_love_waves.md)).
- Love waves sense shallower than Rayleigh waves of the same length. With its own starting model the inversion is much less accurate than that of Rayleigh waves: a median error of 6.4 % against 5.7 % on a synthetic line, 11.2 % against 4.5 % on an areal array with a wide slow basin ([methods section 6](../methods/6_inversion.md#love-waves)).

## See also

- Example: [Love waves and Vsh](../examples/love.md)
- Principle: [methods section 5b](../methods/5b_love_waves.md)
- Settings: [Parameters](../parameters.md#data)
- Both waves together: [Joint inversion](joint_inversion.md)
