# Velocity maps of each period

[中文](velocity_maps.zh.md) | English

`swant maps` inverts the travel times of all pairs at one period for a map of the phase or group velocity. The maps show what was measured, before any step to depth. In the tutorial they come after [Measure dispersion](../tutorial/dispersion.md).

![Phase-velocity maps at five frequencies](../figures/gallery/velocity_maps.svg)

*Phase velocity at five frequencies, from periods of 0.5 to 2 s, 36 stations over 11 × 11 km. Long periods sense deeper ground: the fast body in the north-west appears from 1 s on. Neighbouring periods should look alike; one that stands out has a problem in its measurements.*

## Commands

```bash
swant maps -c my.yaml                  # after swant disp
swant maps -c my.yaml --weight 0.3     # with another smoothing weight; replaces the first maps
```

The periods are those within `inv.band_hz`, the grid is `inv.grid_km` and the smoothing `inv.weight`. The maps are in `output/5_maps/`. Reading them in Python:

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # or "group"
values["v_kms"][:, :, 0]                                      # [lon, lat], the shortest period
```

This example continues from the [two-minute example](../installation.md#a-two-minute-example) (40 s):

```bash
bash examples/methods/maps/run.sh ../swant_quick 8
```

## Notes

- `phase_resolution` and `group_resolution` show the width of the area each value is an average of. Only structures wider than this and than about one wavelength can be interpreted.
- Few rays cross a very slow basin, because the first arrival goes around it. The resolution is low there and the velocity comes out too high.
- For a line, the figure shows velocity along the line against frequency.

[Comparison with the true maps](../validation/synthetic.md#velocity-maps) · [Manual](../manual/6_inversion.md) · [Parameters](../parameters.md#inv-step-4)
