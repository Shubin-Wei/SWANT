# Love waves

[中文](love.zh.md) | English

Love waves move the ground horizontally, across the path. SWANT measures them on two horizontal channels and inverts for Vsh, the velocity of horizontally polarized shear waves. The steps are those of the tutorial, with `--wave love` in the configuration and a check of the azimuths after cleaning.

![Vsh at six depths](../figures/gallery/love.svg)

*Vsh at six depths from Love waves, 36 stations over 11 × 11 km. At the same wavelength Love waves sense shallower ground than Rayleigh waves, so the deep maps show only broad structures. At 2 km, below all structures, only their traces remain.*

## Commands

```bash
swant init   -o love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c love.yaml
swant orient -c love.yaml              # azimuths of the horizontal channels
swant cc     -c love.yaml
swant disp   -c love.yaml
swant inv    -c love.yaml
swant checker -c love.yaml --size 3
```

Channels ending in N and E are taken as north and east. Those ending in 1 and 2 need azimuths, from a [StationXML file](../files.md#azimuths-without-responses) (`--response`) or the SAC header `cmpaz`.

Where the Rayleigh waves of the array have been inverted, their starting model is also the better one for Love waves:

```yaml
inv:
  start_model_file: output/4_inv/data/start_model.csv   # of the Rayleigh waves
  depths_km: [0, 0.2, 0.4, 0.6, 0.8, 1, 1.5, 2, 3]      # the depths in this file
```

The example takes 4 min with 8 cores and uses the starting model of the [two-minute example](../installation.md#a-two-minute-example):

```bash
bash examples/methods/love/run.sh ../swant_quick ../swant_love 8
```

## Notes

- A wrong azimuth mixes Rayleigh waves into the measurement, and later figures do not show it. Run [`swant orient`](azimuths.md) first.
- The transverse correlation keeps a small part of the Rayleigh waves at short distances: up to about 0.6 % of the velocity at two wavelengths. `disp.min_wavelengths: 4` avoids it.
- Choose the band of the reference curve on the F-J spectrum of the Love waves, not on that of the Rayleigh waves.
- Where Vsh and Vsv differ, Love waves alone give a value close to Vsh. The [joint inversion](radial_anisotropy.md) separates the two.

[Comparison with the true model](../validation/synthetic.md#vsh-from-love-waves) · [Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#data)
