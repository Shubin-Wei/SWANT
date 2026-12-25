# Quick example: from records to a 3-D model

[中文](quick.zh.md) | English

The four main steps on a small array whose ground is known: one day of records of 36 stations becomes a 3-D Vs model, to be compared with the truth. Begin here; most of the method examples continue from its results.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: vertical records at 10 Hz, 36 stations over 11 × 11 km | 2 min | 0.6 GB | 0.3 GB |

## Run it

From the root of the repository, with SWANT [installed](../installation.md); `/path/to/quick` is a new folder of your choice, and nothing is written outside it:

```bash
bash examples/quick/run.sh /path/to/quick 8
```

To see what each step does, type the same commands one at a time (`examples/quick/run.sh` is this list):

```bash
W=/path/to/quick2
python examples/scripts/make_quick.py $W --cores 8
swant init -o $W/config.yaml --raw $W/raw --stations $W/stations.txt --out $W/output --velocity 0.8 3.4
python examples/scripts/set_config.py $W/config.yaml cores=8 plots.relief=null
swant clean -c $W/config.yaml
swant cc -c $W/config.yaml
swant disp -c $W/config.yaml
swant inv -c $W/config.yaml
python examples/quick/plot.py $W/config.yaml $W/quick.png
```

`set_config.py` only replaces values in the configuration; editing the file by hand does the same. The two values are the number of cores and no terrain on the maps (the place is invented). Everything else is what `swant init` suggests; [`examples/example.yaml`](../../examples/example.yaml) is the file it writes here, for reading. The scripts of the examples also set `OPENBLAS_NUM_THREADS=1`, which makes these inversions faster and changes the result by rounding only.

## The true model

`examples/scripts/model3d.py`: layers (Vs 0.95 km/s at the surface, 3.15 km/s at 2 km) with three structures: a basin, 30 % slower, down to 0.6 km; a dipping fault zone, 20 % slower, down to 1.8 km; and a buried pluton, 15 % faster, at 0.6–1.6 km. In all figures red is slow and blue is fast, in percent of the velocity outside the structures at the same depth; triangles are stations.

A recovered model is compared with the truth by two numbers for each depth: the correlation r, and the slope, which is the share of the true amplitude that is recovered (1: all of it).

The waves are synthesised along straight paths through maps of phase and group velocity, in the fundamental mode. Bending and scattering of the waves are not part of the test, so real data are harder than this example.

## What you should see

After each step look at its figures, in `output/`:

| Step | Figure | What you should see |
|---|---|---|
| `swant clean` | `1_clean/figures/stations.png` | the 36 stations |
| `swant cc` | `2_cc/figures/ccf_sections.png` | two arrivals, at positive and negative lags, later with distance |
| | `2_cc/figures/noise_direction.png` | noise from all directions |
| `swant disp` | `3_disp/figures/fj_reference.png` | the black reference on the lowest continuous ridge |
| | `3_disp/figures/phase_curves.png` | smooth curves around the reference, 0.5–2.6 Hz |
| | `3_disp/figures/pair_*.png` | the picks on the ridges of three pairs |
| `swant inv` | `4_inv/figures/` | maps and sections of Vs, and the misfit of the travel times |

`quick.png` puts the result beside the truth:

![Quick example: correlations, phase velocities, true and recovered Vs](../../examples/quick/figures/quick.png)

*(a) Correlations against distance. (b) Phase velocities of all pairs and the reference. (c–e) True Vs perturbation. (f–h) Recovered.*

The basin, the fault zone and the pluton are all at their places, with r 0.71–0.83 and 49–76 % of the true amplitude down to 1 km. Your numbers, printed by the last command, should be the same to the second decimal.

## What not to trust

- The edges are blurred, and amplitudes are lower limits.
- At 1 km a weak shadow of the basin remains, although the basin ends at 0.6 km. Below about 0.8 km a value of the model is an average over more than 1 km of depth, as the example on [averaging kernels](resolution.md) shows.

**See also**: [tutorial](../tutorial.md) · [Python example](python.md) · [basics, page 6](../basics/6_resolution.md)
