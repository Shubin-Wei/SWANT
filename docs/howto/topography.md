# Work in steep terrain

[中文](topography.zh.md) | English

## What it does

With a grid of elevations in `data.topography`, distances and rays follow the ground instead of the map, in `swant disp`, `swant inv` and `swant maps`.

## When to use it

- Slopes beyond about 0.1 over a good part of the array. The path along the ground is then longer than the distance on the map, and without the correction velocities come out too low.
- Not together with `inv.travel_times: waves`, `swant checker --waves` or `disp.higher_mode_model`: these are for level ground.

## How to run it

The grid is a NetCDF file as GMT writes it, for example `gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc`. It must hold all stations and should reach two of the longest wavelengths beyond them.

```yaml
data:
  topography: elevation.nc
```

Then run `swant disp` and the steps after it again.

## What to look at

- The columns `stretch_c` and `stretch_u` of `dispersion.csv`: length on the ground over the length on the map. If they are all close to 1, the terrain does not matter for your array.
- `3_disp/log.txt`: the frequencies at which the correction cannot be trusted. Leave them out with `inv.band_hz` if the error matters.

## Limits

Without `data.topography` distances are on the ellipsoid. Over steep terrain the path along the ground is longer than that, and the measured velocities are too low by the same ratio: 1.5 % (phase) and 2.1 % (group) in the median, more than 3.7 % and 4.9 % on one path in twenty, on a synthetic array in mountains with a root-mean-square slope of 0.3 (17°). With the elevations the errors were those on level ground ([section 5](../methods/5_dispersion.md#steep-ground-datatopography)).

The waves follow only relief that is long against the wavelength. Shorter relief scatters them, which can slow them down or speed them up, and is left out. The correction can be trusted where the smoothing keeps at least half of the extra length of the ground, that is, where most of the relief is longer than three wavelengths. In simulations of the elastic wave equation over 20 km of rough ground (two-dimensional, rms slopes of 0.15–0.3) it then left a quarter of the effect on average and 40 % at most. At longer wavelengths it is hardly better than none: the phase was off by the equivalent of 0.01–0.2 km, up to 1 % of the path, and by up to 0.5 km where undulations of about two wavelengths scatter much of the wave into the ground. What is left grows with the square of the slope; at slopes of 0.1 it is six times smaller than at 0.25. Slopes above 0.3 have not been tested.

`swant disp` writes the frequency from which the correction can be trusted to `params.yaml` (`topography_trusted_from_hz`), and warns of the frequencies below it with an upper limit of the error. Leave those out with `inv.band_hz` if the error matters. Correcting them would need a simulation of the complete wave field over the terrain.

Depths in the model are below the smoothed ground, not below sea level.

## See also

- Principle and tests: [methods section 5](../methods/5_dispersion.md#steep-ground-datatopography)
- Settings: [Parameters](../parameters.md#data)
- What was tested: [What has been tested](../tests.md)
