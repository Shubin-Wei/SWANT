# Map phase and group velocities

[中文](velocity_maps.zh.md) | English

## What it does

For every period and each kind of velocity, the travel times of all pairs are inverted for one map of that velocity. No depth is involved, so the maps show what the measurements say before any Vs model. They serve to check the data and the 3-D inversion, to compare with published maps, and as input of other programs.

## When to use it

- To check the measurements before the inversion for depth, or to find out whether a strange structure comes from the measurements or from the step to depth.
- To compare with published maps, or as input of another program.
- Not in the place of the 3-D inversion at long periods: that combines all periods and was nearer the truth there on synthetic data.

## How to run it

It needs only a finished `swant disp`, for Rayleigh or Love waves (`data.wave`), and is independent of `swant inv`:

```bash
swant maps -c config.yaml
```

From a script:

```python
from swant import api

api.run("maps", "config.yaml")
lon, lat, period, values = api.read_maps("config.yaml", "phase")  # or "group"
values["v_kms"][:, :, 0]  # [lon, lat]: the map of the shortest period
```

It uses the settings of the 3-D inversion: `inv.band_hz`, `inv.grid_km`, `inv.weight`, `inv.damping`, `inv.iterations` and `inv.outlier_mad`. Phase and group velocities are both mapped, whatever `inv.data` says. The periods, the number of pairs a period needs and the grid follow the rules of [section 6](../methods/6_inversion.md), so with phase velocities in both the maps and the 3-D model have the same nodes.

The weight that suits the 3-D model need not suit the maps. Repeat them with a weight a few times larger and smaller, and interpret what stays:

```bash
swant maps -c config.yaml --weight 0.3
```

The smoothing length grows with the wavelength, so a weight that suits the 3-D model can be too strong for the maps of the longest periods.

## What to look at

In a good result, neighbouring periods show similar maps that change gradually. The residual in `fit.png` is about as small as the errors of the measurements, for every period. A feature is wider than the resolution at its place, and the resolution map has no dark spot there.

In `5_maps/figures`:

- `phase_velocity.png`, `group_velocity.png`: the maps of at most 12 periods, each with its own colour scale and the number of paths;
- `phase_resolution.png`, `group_resolution.png`: the resolution of the same maps;
- `phase_profile.png`, `group_profile.png`: for a line array, in the place of these: velocity and resolution against the distance along the line and the frequency (periods, for long ones). The values are those of the same 2-D inversion at the line;
- `fit.png`: residual, number of travel times, and median resolution and wavelength against frequency.

In `5_maps/data`: `maps.csv` with the values at every node and period (also outside the array, where they come from the smoothing and `resolution_km` is nan), `fit.csv` with one row per period, and `stations.csv`.

If the maps look right and the 3-D model does not, the cause is in the step to depth: starting model, Vp/Vs, depth nodes. If the maps themselves look wrong, look at the measurements. On the synthetic areal array the velocities computed from the 3-D model and the direct maps differ by 0.1–0.8 % in the median up to 0.67 s and by 1.5–2.0 % at 1–2.5 s. At these long periods the 3-D model was nearer the truth (0.6–1.0 % against 2.0–2.8 %), and also in the basin with few rays, because it combines all periods; an error of one period can then show in the maps and not in the model.

## Limits

What not to interpret:

- **Places with few or no rays, also inside the array.** The first arrival goes around a slow basin when that is quicker. In the synthetic areal array the map is a third too fast in the middle of the basin at 0.5 s, and almost half at 0.67 s, although stations stand in it. DWS there is 1–2 % of its value outside, and `phase_resolution.png` shows a dark spot.
- **Narrow slow zones.** They come out wider and weaker than they are.
- **The longest periods.** Few pairs are long enough for them, and each value averages over a large part of the array.
- **Speckles at short periods** that change from one period to the next or disappear with a larger `inv.weight`.
- **Values between the stations and the edge of the grid, and beside a line.**

The resolution contains the paths and the smoothing. With the default `inv.travel_times: rays` it leaves out that waves average over about a wavelength around the ray (with `waves` it is contained), so where it is smaller than the wavelength (`fit.png`, c), read details below about half a wavelength with caution; Wang et al. (2017) do not interpret them.

The errors against the true maps of three synthetic data sets are in [methods section 6c](../methods/6c_period_maps.md#accuracy-on-synthetic-data): the medians are 0.5–5.4 %, and up to 12 % for the group velocities of the line.

## See also

- Examples: [Maps of phase velocity](../examples/maps.md), [Open records of a regional network](../examples/regional.md)
- Principle, resolution and accuracy: [methods section 6c](../methods/6c_period_maps.md)
- Reading the maps in Python: [read_maps](../api.md#results)
- Settings: [Parameters](../parameters.md#inv-step-4)
