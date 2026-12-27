# Topography

[中文](topography.zh.md) | English

On steep ground the path along the surface is longer than the distance on a map, and velocities from the map distance come out too low. With a grid of elevations SWANT measures distances and traces rays along the ground.

![A path over steep ground, and the velocity change against the slope](../figures/gallery/topography.svg)

*Left: a path over steep ground and its length on the map. Right: how much too low the velocity is without the correction, against the root-mean-square slope of the ground.*

## Commands

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

The grid must hold all stations and should reach two of the longest wavelengths beyond them. A spacing of about a tenth of the shortest wavelength is enough; a finer grid only takes longer (some minutes for 2000 × 1500 points).

## Notes

- It matters where slopes exceed about 0.1 (6°) over much of the array.
- `dispersion.csv` gives for each value the length on the ground divided by that on the map (`stretch_c`, `stretch_u`).
- Waves follow relief that is longer than about three wavelengths. `log.txt` names the frequencies below which the correction is not reliable; `inv.band_hz` leaves them out.
- Depths in the model are below the smoothed ground, not below sea level.
- It cannot be combined with `inv.travel_times: waves` or `disp.higher_mode_model`.

[Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#data)
