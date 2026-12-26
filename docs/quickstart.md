# Quick start

[中文](quickstart.zh.md) | English

This example takes one day of synthetic noise at 36 stations through the whole program in about two minutes on 8 cores. It shows that the installation works and what the figures look like; the [tutorials](tutorial.md) then explain each method.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: vertical records at 10 Hz, 36 stations over 11 × 11 km | 2 min | 0.6 GB | 0.3 GB |

## Run it

After [installing](installation.md) SWANT, in the folder of the repository:

```bash
conda activate swant
bash examples/quick/run.sh ../swant_quick 8
```

`../swant_quick` is a new folder for the data and the results, and 8 the number of cores. Keep the folder: several tutorials continue from it. The script makes the records, writes a configuration with `swant init` and runs `swant clean`, `swant cc`, `swant disp` and `swant inv`. The [tutorial on Rayleigh waves](tutorial/rayleigh.md) goes through the same commands one at a time.

## Look at the results

Every step writes its figures to `../swant_quick/output/<step>/figures/`.

**Correlations.** In `2_cc/figures/ccf_sections.png` two arrivals move away from zero lag as the distance between the stations grows. These are the surface waves.

![Correlations against distance in four frequency bands](figures/tutorial/ccf_sections.png)

**Dispersion.** In `3_disp/figures/fj_reference.png` the black curve follows the bright ridge of the fundamental mode: the speed of the waves at each frequency.

![F-J spectrum with the reference curve](figures/tutorial/fj_reference.png)

**Model.** `4_inv/figures/slices.png` shows Vs at each depth: the basin in the south-west, the fault zone from south to north-east and, from 0.6 km down, the fast pluton in the north.

![Vs at eight depths](figures/tutorial/slices.png)

## Compare with the true model

The last command of the script prints the correlation r of the recovered with the true Vs perturbation at each depth, and the slope, the share of the amplitude that comes back. Down to 1 km r is 0.71–0.83 and the slope 0.49–0.74; your numbers should agree to the second decimal. `quick_maps.png` shows both models.

![Quick example: correlations and phase velocities](../examples/quick/figures/quick.png)

*(a) Correlations against distance. (b) Phase velocities of all pairs and the reference.*

![True and recovered Vs at three depths](../examples/quick/figures/quick_maps.png)

*(a–c) True Vs perturbation. (d–f) Recovered; dashed: the true outlines.*

## The true model

Most examples of this site use the same ground (`examples/scripts/model3d.py`): layers with Vs from 0.95 km/s at the surface to 3.15 km/s at 2 km, and three structures.

| Structure | Vs against the layers | Depth |
|---|---|---|
| basin | −30 % | surface to 0.6 km |
| dipping fault zone | −20 % | surface to 1.8 km |
| buried pluton | +15 % | 0.6–1.6 km |

In the figures red is slow, blue is fast, in percent of the velocity outside the structures at the same depth, and triangles are stations.

The waves are synthesised along straight paths through maps of phase and group velocity, in the fundamental mode. Bending and scattering are not part of it, so real data are harder than this example.

## Next

- Choose a [tutorial](tutorial.md) by the result you want.
- With your own records, begin with [Prepare the input](tutorial/0_prepare.md).
- With correlations from another program or a data set, see [Existing correlations](tutorial/existing_correlations.md).
