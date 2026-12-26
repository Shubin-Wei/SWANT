# Maps of phase and group velocity

[中文](velocity_maps.zh.md) | English

`swant maps` inverts the travel times of all pairs at each period for one map of the phase or group velocity. No depth is involved: the maps show what was measured, before any model of Vs.

## When to use it

- The maps themselves are your result, or the input of another program.
- You want to compare with published maps.
- You want to know whether a structure of the 3-D model comes from the data or from the step to depth.

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the records of the [quick start](../quickstart.md): 36 stations over 11 × 11 km | 1 min for the measurements, 40 s for the maps | 0.6 GB | 0.3 GB |

With your own data: a finished `swant disp`, for Rayleigh or Love waves. `swant inv` is not needed.

## How it works

For one period the map v minimizes

```math
\min\ \left\|W\,\frac{t_{\mathrm{obs}}-t(v)}{t_{\mathrm{obs}}}\right\|^2 + w^2\left\|D\,u\right\|^2 + d^2\left\|u\right\|^2,\qquad u=\frac{v-v_0}{v_0}
```

the usual tomography of single periods (Barmin et al. 2001; Lin et al. 2008). The travel times t(v) follow rays traced in the present map, because they bend around slow basins; v₀ is the median velocity of the pairs. Data and smoothing weight are those of the 3-D inversion, so the maps have the nodes of the model. The full form is in [Methods 6c](../methods/6c_period_maps.md).

## Steps

Begin in the folder of the repository, here called `SWANT`. If you have the results of the quick start, go into its folder and begin at step 3, with `config.yaml` for `my.yaml`.

### 1. Make the data and write the configuration

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_maps --cores 8
cd ../swant_maps
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

### 2. Clean, correlate and measure

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
```

Check the reference curve in `output/3_disp/figures/fj_reference.png` before you go on: a wrong count of cycles shows as an anomaly in the maps. More on these steps: [Prepare the input](0_prepare.md), [Clean](1_clean.md), [Correlate](2_correlate.md), [Measure dispersion](3_dispersion.md).

### 3. Make the maps

```bash
swant maps -c my.yaml
```

It maps both kinds of velocity at the periods of `inv.band_hz`, on the grid `inv.grid_km`, with the smoothing `inv.weight`. To see what depends on the smoothing, run it again with another weight; the results replace the first, so keep a copy of `output/5_maps`:

```bash
cp -r output/5_maps maps_default
swant maps -c my.yaml --weight 0.3
```

### 4. Read the maps in Python

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # or "group"
values["v_kms"][:, :, 0]  # [lon, lat]: the map of the shortest period
```

`output/5_maps/data/maps.csv` holds the same values as a table.

## Read the result

In `output/5_maps/figures`:

- **`phase_velocity.png`** and **`group_velocity.png`** are the maps. Neighbouring periods sense nearly the same ground, so they look similar and change gradually. A period that stands out has a problem in its measurements.
- **`phase_resolution.png`** and **`group_resolution.png`** give the width of the area each value is an average of. Interpret structures that are wider.
- **`fit.png`** shows residual and number of travel times at each period.
- For a line, `phase_profile.png` and `group_profile.png` show velocity along the line against frequency.

Keep in mind:

- Few rays cross a strongly slow basin, because the first arrival goes around it. The resolution is poor there and the velocity comes out too fast.
- At the longest periods few pairs are long enough, and each value is an average over a large part of the array.
- Values outside the stations, or beside a line, come from the smoothing.

## If it does not look right

| What you see | What to change |
|---|---|
| one period differs from its neighbours | its measurements ([Look at the curves](3_dispersion.md#look-at-the-curves)), or leave it out with `inv.band_hz` |
| streaks along paths | a larger weight, `--weight` |
| long periods almost uniform | a smaller weight; the one that suits the 3-D model can be too strong there |
| the maps look right but the 3-D model does not | the starting model, Vp/Vs and the depth nodes of `swant inv` |

## Compared with the true maps

```bash
python ../SWANT/examples/methods/maps/plot.py my.yaml maps.png
```

![True and recovered phase-velocity maps at three periods, and their resolution](../../examples/methods/maps/figures/maps.png)

*(a–c) True phase velocity, in percent of its median. (d–f) The maps of `swant maps`. (g–i) Their resolution.*

| Period (s) | 0.5 | 0.67 | 1.0 | 1.33 | 2.0 |
|---|---|---|---|---|---|
| Phase velocity: correlation with the truth | 0.25 | 0.86 | 0.89 | 0.84 | 0.72 |
| Phase velocity: share of the amplitude | 0.09 | 0.64 | 0.73 | 0.69 | 0.56 |
| Group velocity: correlation with the truth | 0.19 | 0.54 | 0.75 | 0.73 | – |
| Group velocity: share of the amplitude | 0.06 | 0.27 | 0.42 | 0.49 | – |

*SWANT 4.1.0. The shortest group period is 0.53 s; at 2 s no pair is long enough for a group velocity.*

From 0.67 to 2 s the phase-velocity maps show the basin, the fault zone and the pluton. The group-velocity maps are weaker, because a group arrival is known less exactly than a phase. At 0.5 s neither map can be used: most values were rejected and the first arrivals avoid the slow basin, which is the white area in (g). Maps of a regional network against published ones: [Results compared](../comparison/published.md).

## With your own data

Run steps 1 to 3 with your files:

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt \
    --out output
```

Add `--wave love` for Love waves. Compare the maps for two or three weights and interpret what stays.

## See also

- Methods: [maps of single periods](../methods/6c_period_maps.md)
- Settings: [Parameters](../parameters.md#inv-step-4)
- [Regional networks](regional.md): maps of open records against published velocities
