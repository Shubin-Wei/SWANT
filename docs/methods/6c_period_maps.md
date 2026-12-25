# 6c. Phase and group velocity maps (`swant maps`)

[中文](6c_period_maps.zh.md) | English

**What it does.** For every period and each kind of velocity, the travel times of all pairs are inverted for one map of that velocity. No depth is involved, so the maps show what the measurements say before any Vs model. They serve to check the data and the 3-D inversion, to compare with published maps, and as input of other programs.

**How to tell a good result.** Neighbouring periods show similar maps that change gradually. The residual in `fit.png` is about as small as the errors of the measurements, for every period. A feature is wider than the resolution at its place, and the resolution map has no dark spot there.

## Running it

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

It uses the settings of the 3-D inversion: `inv.band_hz`, `inv.grid_km`, `inv.weight`, `inv.damping`, `inv.iterations` and `inv.outlier_mad`. Phase and group velocities are both mapped, whatever `inv.data` says. The periods, the number of pairs a period needs and the grid follow the rules of [section 6](6_inversion.md), so with phase velocities in both the maps and the 3-D model have the same nodes.

## Method

This is the usual surface-wave tomography of single periods (Barmin et al. 2001; Lin et al. 2008). For one period the map v minimizes

```math
\min\ \frac{1}{S_W}\left\|W\,\frac{t_{\mathrm{obs}}-t(v)}{t_{\mathrm{obs}}}\right\|^2 + \frac{w^2}{n}\left\|D\,u\right\|^2 + \frac{d^2}{n}\left\|u\right\|^2,\qquad u=\frac{v-v_0}{v_0}
```

with the Huber weights W, S_W the sum of their squares, w = `inv.weight`, d = `inv.damping`, n the number of nodes, and D the first differences between neighbouring nodes scaled to a third of the median wavelength of that period. The reference and starting value v₀ is the median velocity of the pairs. It is the inversion of `swant inv` for a model of one layer whose velocity is the map itself, and the same code computes it.

Two choices differ between programs:

- **Rays.** They are traced again in the present map by fast marching, as in the 3-D inversion. Barmin et al. (2001) and Lin et al. (2008) keep them on great circles, which is enough where velocities vary by a few percent, but not in and around slow basins.
- **Smoothing.** Its strength is often taken from the corner of an L-curve (Roux et al. 2016; Zigone et al. 2019; Magrini et al. 2022). Here it is `inv.weight`, one weight for all periods. An L-curve of all periods together had a corner on the synthetic line but none on the synthetic Love waves, so it cannot be a default. Repeat the maps with a weight a few times larger and smaller, and interpret what stays:

```bash
swant maps -c config.yaml --weight 0.3
```

The smoothing length grows with the wavelength, so a weight that suits the 3-D model can be too strong for the maps of the longest periods.

The values written are those of the cubic B-spline at the nodes, whose coefficients are the unknowns.

## Resolution

`resolution_km` is the horizontal resolution of Lin et al. (2008) after Levshin et al. (2005): two standard deviations of the Gaussian that fits a row of the resolution matrix (Barmin et al. 2001, their equation 34), at least the grid spacing. It is the quantity `swant resolution` gives for the 3-D model ([section 7](7_resolution.md)). `centre_offset_km` is the distance from the node to the centre of the same row: where it is not small against the resolution, the value belongs to a place beside the node. `dws` is the sum of the derivatives of the travel times with respect to the node. Where it is far below its usual value on the map, or 0, hardly any ray passes and the value comes from the surroundings. `resolution_km` is empty (nan) where the data do not resolve the node at all; the figures show the nearest value there.

The resolution contains the paths and the smoothing. With the default `inv.travel_times: rays` it leaves out that waves average over about a wavelength around the ray (with `waves` it is contained), so where it is smaller than the wavelength (`fit.png`, c), read details below about half a wavelength with caution; Wang et al. (2017) do not interpret them.

## Results

In `5_maps/figures`:

- `phase_velocity.png`, `group_velocity.png`: the maps of at most 12 periods, each with its own colour scale and the number of paths;
- `phase_resolution.png`, `group_resolution.png`: the resolution of the same maps;
- `phase_profile.png`, `group_profile.png`: for a line array, in the place of these: velocity and resolution against the distance along the line and the frequency (periods, for long ones). The values are those of the same 2-D inversion at the line;
- `fit.png`: residual, number of travel times, and median resolution and wavelength against frequency.

In `5_maps/data`: `maps.csv` with the values at every node and period (also outside the array, where they come from the smoothing and `resolution_km` is nan), `fit.csv` with one row per period, and `stations.csv`.

## Accuracy on synthetic data

The maps of the synthetic examples against the true maps, with the settings of the examples. The error is |map / true − 1| at the nodes within the array (the line: at the stations); the range is that over the periods. "One velocity" is the error of the reference v₀ alone, the map before the inversion.

| Set | Velocity | Periods | Median error | One velocity | 95 % of the nodes below |
|---|---|---|---|---|---|
| areal, 99 stations, weight 1.0 | phase | 0.2–0.5 s | 0.5–0.6 % | 2.9–3.3 % | 12–31 % |
| | phase | 0.67–2.5 s | 1.2–2.8 % | 1.7–3.1 % | 5–41 % |
| | group | 0.2–2 s | 1.0–4.3 % | 3.1–7.4 % | 10–36 % |
| line, 80 stations, weight 0.2 | phase | 0.2–0.67 s | 0.7–1.8 % | 16–18 % | 5–7 % |
| | phase | 1–2.5 s | 1.5–4.9 % | 2.1–4.9 % | 4–10 % |
| | group | 0.2–1.33 s | 0.8–12 % | 7–27 % | 5–30 % |
| Love, 36 stations, weight 0.15 | phase | 0.5–2 s | 2.0–5.4 % | 0.6–5.9 % | 14–53 % |
| | group | 0.56–1.33 s | 3.3–5.4 % | 0.3–3.9 % | 17–44 % |

The large errors of a few nodes are at the edges of the basin and in the fault zone, whose velocity steps the maps smooth, and in the basin where few rays pass. With a weight of 0.2 instead of 1.0 the medians of the areal phase maps at 1–2.5 s fall from 2.0–2.8 % to 1.1–1.3 %, and those at 0.2–0.33 s rise from 0.5 % to 0.6–0.9 %. **Some maps were no better than one velocity in the median error:** the phase velocity of the areal array at 2–2.5 s and its group velocity at 1.33–2 s, the line at 1 s (phase) and 1.33 s (group), and of the 36 stations with Love waves the phase velocity at 0.5, 0.67 and 2 s and the group velocity except at 1 s. These are the periods with the fewest pairs, or the shortest ones of a sparse array. The maps still show the strong anomalies: the error below which 95 % of the nodes lie is smaller than that of one velocity at every period of the areal array and the line's phase velocity.

On three months of records of a regional array of 68 stations about 60 km apart, the phase velocity maps at 10–25 s differ from those of Ekström (2017), measured from ten years of records with another method, by −0.3 to +0.1 % in the median and scatter by 0.8–1.1 %, with correlations of 0.89–0.92.

## What not to interpret

- **Places with few or no rays, also inside the array.** The first arrival goes around a slow basin when that is quicker. In the synthetic areal array the map is a third too fast in the middle of the basin at 0.5 s, and almost half at 0.67 s, although stations stand in it. DWS there is 1–2 % of its value outside, and `phase_resolution.png` shows a dark spot.
- **Narrow slow zones.** They come out wider and weaker than they are.
- **The longest periods.** Few pairs are long enough for them, and each value averages over a large part of the array.
- **Speckles at short periods** that change from one period to the next or disappear with a larger `inv.weight`.
- **Values between the stations and the edge of the grid, and beside a line.**

If the maps look right and the 3-D model does not, the cause is in the step to depth: starting model, Vp/Vs, depth nodes. If the maps themselves look wrong, look at the measurements. On the synthetic areal array the velocities computed from the 3-D model and the direct maps differ by 0.1–0.8 % in the median up to 0.67 s and by 1.5–2.0 % at 1–2.5 s. At these long periods the 3-D model was nearer the truth (0.6–1.0 % against 2.0–2.8 %), and also in the basin with few rays, because it combines all periods; an error of one period can then show in the maps and not in the model.
