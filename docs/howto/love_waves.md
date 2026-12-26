# Measure Love waves

[中文](love_waves.zh.md) | English

With `--wave love` SWANT turns the two horizontal channels across each path, the direction in which Love waves move the ground, and measures and inverts them for Vsh. Rayleigh and Love waves are two runs from the same records, each with its own configuration and output folder.

## When to use it

- The stations have two horizontal channels with known azimuths.
- You want Vsh, or [Vsh/Vsv](joint_inversion.md) from both waves.

## Run it

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c my_love.yaml
swant orient -c my_love.yaml      # check the azimuths before going on
swant cc     -c my_love.yaml
swant disp   -c my_love.yaml
swant inv    -c my_love.yaml
```

**Channels.** The codes are `*[N1]` and `*[E2]` by default; give others with `--horizontal`, for example `--horizontal "DPN" "DPE"`. Channels ending in N and E are taken as north and east. Those ending in 1 and 2 need azimuths, from a StationXML file (`--response`) or the SAC header `cmpaz`.

**Starting model.** When the Rayleigh waves of the array have been inverted, start from their model: copy `4_inv/data/start_model.csv` beside the configuration, name it in `inv.start_model_file`, and give its depths in `inv.depths_km`.

## Look at the result

The figures are read as in the [tutorial](../tutorial.md), with these differences:

- `2_cc` shows the transverse correlations. Some Rayleigh energy remains at short distances.
- `3_disp/figures/fj_reference.png` uses both components, which removes the Rayleigh waves, so its ridges are Love modes. Choose guide points and band from this figure, not from the Rayleigh run.
- `4_inv/figures/start_model.png` deserves a closer look than for Rayleigh waves, because more of the starting model remains in the result.

## Notes

- Check the azimuths. A wrong one mixes Rayleigh waves into the measurement, and the figures do not show it ([Check the azimuths](azimuths.md)).
- Love waves sense shallower depths than Rayleigh waves of the same length. The starting model of the Rayleigh waves therefore helps.
- On short paths Rayleigh waves can still shift the phase velocity, by about 0.6 % at 2 wavelengths when both waves are equally strong. Raise `disp.min_wavelengths` to 4 where this matters.
- `disp.direction_correction` and `swant sources` are for Rayleigh waves only.

## See also

- Example: [Love waves and Vsh](../examples/love.md)
- Method: [Methods 5b](../methods/5b_love_waves.md)
- Settings: [Parameters](../parameters.md#data)
