# Group velocities in the inversion

[中文](group_velocity.zh.md) | English

`swant disp` measures the speed of a crest, the phase velocity, and that of the wave packet, the group velocity. This tutorial inverts the group velocities alone and together with the phase velocities.

## When to use it

- The number of cycles cannot be settled, for instance because no reference curve can be found. Group velocities do not need it.
- You want to see whether both kinds of data lead to the same structure.
- You want a little more detail near the surface: at the same frequency the group velocity senses shallower ground.

Otherwise keep the default, `inv.data: phase`. Phase velocities are more accurate, and there are more of them.

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the records of the [quick start](../quickstart.md): 36 stations over 11 × 11 km | 2 min to the phase-velocity model, 1.5 min for the other two | 0.6 GB | 0.6 GB |

With your own data: a finished `swant disp`. A group velocity needs a path of three wavelengths, against two for the phase velocity, so long periods are missing first.

## How it works

The envelope of the narrow-band correlation peaks at the time t<sub>g</sub>; the group velocity is U = r/t<sub>g</sub>. The phase gives c = r/t only when the whole number of cycles N is known:

```math
t = t_{\mathrm{phase}} + \frac{N}{f}
```

U needs no N, but the top of a broad envelope is read less exactly than a phase ([Background, page 3](../basics/3_phase_and_group.md)). The inversion for Vs is the same for both. For U, rays and depth sensitivities are those of the map of group velocity. With `both`, all travel times enter one misfit ([Methods 6](../methods/6_inversion.md#data-and-period-selection)).

## Steps

Begin in the folder of the repository, here called `SWANT`. If you have the results of the quick start, `bash examples/methods/group_velocity/run.sh ../swant_quick ../swant_group 8` makes the last two steps in one go.

### 1. Make the data and write the configuration

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_group --cores 8
cd ../swant_group
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

### 2. Clean, correlate, measure, invert

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

This is the usual run with phase velocities; the others are compared with it. `output/3_disp/figures/group_curves.png` shows the group velocities. They have to form one bundle around the median. More on these steps: [Prepare the input](0_prepare.md), [Clean](1_clean.md), [Correlate](2_correlate.md), [Measure dispersion](3_dispersion.md).

### 3. Invert group velocities, and both

A second inversion in the same output folder would replace the first. Copy the measurements into a new folder for each:

```bash
START=output/4_inv/data/start_model.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' $START)
for data in group both; do
    mkdir -p output_$data
    cp -r output/{1_clean,2_cc,3_disp} output_$data/
    cp my.yaml $data.yaml
    python ../SWANT/examples/scripts/set_config.py $data.yaml \
        output_dir=output_$data inv.data=$data \
        inv.grid_km=0.5 inv.start_model_file=$START inv.depths_km="[$DEPTHS]"
    swant inv -c $data.yaml
done
```

`inv.data` is the setting that matters: `phase`, `group` or `both`. Grid, depth nodes and starting model are set to those of the first run, so that only the data differ. With your own data you can leave them out and let SWANT choose.

## Read the result

- **`4_inv/log.txt`** gives the residuals of the two kinds separately. Before you prefer `both`, compare them: if the group velocities fit much worse, they add errors rather than structure.
- **`4_inv/figures/slices.png`** of the three runs: structures in all three are supported by both kinds of data.
- **`3_disp/figures/rejections.png`** shows why values are missing. Group velocities drop out at long periods first.

## If it does not look right

| What you see | What to change |
|---|---|
| few group velocities | `disp.group_min_wavelengths` is 3 by default; below that the packet overlaps with the other half of the correlation |
| group curves in two bundles | another mode, or a window that is too wide: `disp.group_window` |
| group and phase give different structure at the same depth | the cycle counts of the phase velocities ([Check the reference curve](3_dispersion.md#check-the-reference-curve)) |
| `both` fits the phase velocities worse than `phase` alone | keep `phase` |

## Compared with the true model

```bash
python ../SWANT/examples/methods/group_velocity/plot.py my.yaml group.yaml both.yaml group_velocity.png
```

![Recovery with phase velocities, group velocities and both](../../examples/methods/group_velocity/figures/group_velocity.png)

*Correlation with the true Vs perturbation (a), and share of its amplitude (b), at each depth.*

![The true model and the three recovered ones at two depths](../../examples/methods/group_velocity/figures/group_velocity_maps.png)

*The true Vs perturbation and the three models at the surface (a–d) and at 0.4 km (e–h); dashed: the true outlines.*

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation: phase | 0.80 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| Correlation: group | 0.48 | 0.66 | 0.70 | 0.57 | 0.58 | 0.48 | 0.18 |
| Correlation: both | 0.74 | 0.84 | 0.81 | 0.72 | 0.78 | 0.77 | 0.63 |
| Share of the amplitude: phase | 0.49 | 0.60 | 0.63 | 0.76 | 0.70 | 0.64 | 0.49 |
| Share of the amplitude: group | 0.30 | 0.41 | 0.54 | 0.55 | 0.40 | 0.33 | 0.16 |
| Share of the amplitude: both | 0.51 | 0.68 | 0.73 | 0.71 | 0.61 | 0.65 | 0.55 |

*SWANT 4.0.0.*

Phase velocities alone give a better model than group velocities alone at every depth. Adding group velocities recovers more of the amplitude at 0.2 to 0.4 km and changes the rest little.

## With your own data

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt \
    --out output
```

Run steps 2 and 3, compare the residuals of the two kinds, and keep `phase` unless the group velocities add structure that you can also see in their maps ([swant maps](velocity_maps.md)).

## See also

- [Background: phase and group velocity](../basics/3_phase_and_group.md)
- Methods: [measurement](../methods/5_dispersion.md), [inversion](../methods/6_inversion.md)
- Settings: [Parameters](../parameters.md#inv-step-4)
