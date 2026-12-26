# Work in steep terrain

[中文](topography.zh.md) | English

On steep ground the path along the surface is longer than the distance on a map, and velocities computed from the map distance are too low. With a grid of elevations in `data.topography`, `swant disp`, `swant inv` and `swant maps` measure distances and trace rays along the ground.

**Where it belongs:** set it before `swant disp`; the inversion and the maps follow it. Both waves.

## When to use it

Where slopes exceed about 0.1 (6°) over a good part of the array. With a root-mean-square slope of 0.3 the velocities are about 2 % too low without it.

## Run it

Make a NetCDF grid with GMT. It must hold all stations and should reach two of the longest wavelengths beyond them:

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

Then run `swant disp` and the later steps again.

## Look at the result

- `dispersion.csv`: `stretch_c` and `stretch_u` are the length on the ground divided by the length on the map. When all are close to 1, the terrain does not matter for your array.
- `3_disp/log.txt` names the frequencies below which the correction is not reliable, with an upper limit of the error. Leave them out with `inv.band_hz` if that error matters.

## Notes

- Waves follow relief that is long against the wavelength. The correction is reliable where most of the relief is longer than about three wavelengths; shorter relief scatters the waves, which is not modelled.
- Depths in the model are below the smoothed ground, not below sea level.
- It cannot be combined with `inv.travel_times: waves`, `swant checker --waves` or `disp.higher_mode_model`.

## See also

- Method: [Methods 5](../methods/5_dispersion.md#steep-ground-datatopography)
- Settings: [Parameters](../parameters.md#data)
