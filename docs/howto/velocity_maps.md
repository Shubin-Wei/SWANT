# Map phase and group velocities

[中文](velocity_maps.zh.md) | English

`swant maps` inverts the travel times of all pairs at each period for a map of the phase or group velocity. No depth is involved, so the maps show the measurements before any Vs model.

![True and recovered phase-velocity maps at three periods, and their resolution](../../examples/methods/maps/figures/maps.png)

*Synthetic array. Left: true phase velocity; middle: the map; right: its resolution.*

## When to use it

- To look at the measurements before inverting for depth.
- To find out whether a structure of the 3-D model comes from the data or from the step to depth.
- To compare with published maps, or as input of another program.

## Run it

It needs only a finished `swant disp`, for Rayleigh or Love waves:

```bash
swant maps -c my.yaml
swant maps -c my.yaml --weight 0.3      # with another smoothing weight
```

The settings are those of the 3-D inversion (`inv.band_hz`, `inv.grid_km`, `inv.weight` and others), so the maps have the same nodes as the model. Phase and group velocities are both mapped.

In Python:

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # or "group"
values["v_kms"][:, :, 0]  # [lon, lat]: the map of the shortest period
```

## Look at the result

In `5_maps/figures`:

- `phase_velocity.png` and `group_velocity.png` show the maps. Neighbouring periods should look similar and change gradually.
- `phase_resolution.png` and `group_resolution.png` show the resolution at each place. Interpret structures that are wider than it.
- `phase_profile.png` and `group_profile.png` replace these for a line array: velocity along the line against frequency.
- `fit.png` shows the residual and the number of travel times at each period.

`5_maps/data/maps.csv` holds the values at every node and period.

If the maps look right and the 3-D model does not, check the starting model, Vp/Vs and the depth nodes. If the maps look wrong, go back to the measurements.

## Notes

- Compare maps with two or three weights and interpret what stays. The weight that suits the 3-D model can be too strong at the longest periods.
- Few rays cross a strongly slow basin, because the first arrival goes around it. The resolution map is dark there, and the velocity comes out too fast.
- At the longest periods few pairs are long enough, and each value averages over a large part of the array.
- Values outside the stations, or beside a line, come from the smoothing.

## See also

- Examples: [Maps of phase velocity](../examples/maps.md), [Open records of a regional network](../examples/regional.md)
- Method: [Methods 6c](../methods/6c_period_maps.md)
- Settings: [Parameters](../parameters.md#inv-step-4)
