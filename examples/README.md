# Examples

[中文](README.zh.md) | English

Six synthetic examples. The true model is known in all of them, so that every figure can compare SWANT with the truth.
Begin with the quick one.

| Example | What it teaches | Time, 8 cores | Disk |
|---|---|---|---|
| [`quick/`](#quick-from-records-to-a-3-d-model) | the four main steps, from one day of records of 36 stations to a 3-D Vs model; reading the results in Python | 3 min | 0.3 GB |
| [`methods/resolution/`](#resolution-what-a-value-of-the-model-is-the-average-of) | averaging kernels (`swant resolution`): what a value of the model is the average of | 20 s | with `quick/` |
| [`methods/love/`](#love-love-waves-and-vsh) | Love waves from the horizontal channels, a Vsh model | 3 min | 0.5 GB |
| [`methods/joint/`](#joint-vsv-and-vshvsv) | your own correlations as input (SAC files); Rayleigh and Love waves inverted together for Vsv and Vsh/Vsv (`swant joint`) | 9 min | 0.1 GB |
| [`workflows/areal/`](#areal-and-line-two-full-examples) | a full areal array: 100 stations, 48 h of records; measurements, model and checkerboard against the truth | 35 min (14 cores) | 3.5 GB |
| [`workflows/line/`](#areal-and-line-two-full-examples) | the same for a line: 81 stations over 16 km | 30 min (14 cores) | 2.5 GB |

Run the commands from the root of the repository, with SWANT installed ([main README](../README.md)); `/path/to/...` are
new folders of your choice. The times were measured on a server with 8 cores in use (`workflows/areal/` and `workflows/line/`: 14 cores),
including the synthesis of the data. A run writes only into its work folder.

## The true model

`scripts/model3d.py`: layers (Vs 0.95 km/s at the surface, 3.15 km/s at 2 km) with three structures: a basin, 30 %
slower, down to 0.6 km; a dipping fault zone, 20 % slower, down to 1.8 km; and a buried pluton, 15 % faster, at
0.6–1.6 km. In all figures red is slow and blue is fast, in percent of the velocity outside the structures at the same
depth; triangles are stations. A recovered model is compared with the truth by two numbers for each depth: the
correlation r, and the slope, which is the share of the true amplitude that is recovered (1: all of it).

The waves are synthesised along straight paths through maps of phase and group velocity (fundamental mode; `workflows/areal/` and
`workflows/line/` also the first higher mode). Bending and scattering of the waves are not part of the test, so real data are
harder than these examples.

## `quick/`: from records to a 3-D model

```bash
bash examples/quick/run.sh /path/to/quick 8
```

This synthesises one day of vertical records at 10 Hz and runs the whole chain. To see what each step does, type the
same commands one at a time (`examples/quick/run.sh` is this list):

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

`set_config.py` only replaces values in the configuration; editing the file by hand does the same. The two values are the
number of cores and no terrain on the maps (the place is invented). Everything else is what `swant init` suggests.
The scripts of the small examples also set `OPENBLAS_NUM_THREADS=1`, which makes these inversions faster and changes the
result by rounding only.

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

![Quick example: correlations, phase velocities, true and recovered Vs](quick/figures/quick.png)

*(a) Correlations against distance. (b) Phase velocities of all pairs and the reference. (c–e) True Vs perturbation.
(f–h) Recovered.*

The basin, the fault zone and the pluton are all there, with r 0.71–0.83 and 50–74 % of the true amplitude down to 1 km. Two things
to notice: the edges are blurred, and at 1 km a weak shadow of the basin remains although the basin ends at 0.6 km.
Below about 0.8 km a value of the model is an average over more than 1 km of depth, as the next example shows.

### Reading the results in Python

`swant.api` returns the results as NumPy arrays ([API](../docs/api.md)). This draws the model at 1 km:

```python
import matplotlib.pyplot as plt
import numpy as np
from swant import api

cfg = api.load_config("/path/to/quick/config.yaml")
lon, lat, depth, model = api.read_model(cfg)       # model["vs_kms"][longitude, latitude, depth]
k = np.argmin(abs(depth - 1.0))
plt.pcolormesh(lon, lat, model["vs_kms"][:, :, k].T, cmap="RdBu", shading="gouraud")
plt.colorbar(label="Vs (km/s) at %g km" % depth[k])
plt.savefig("vs_1km.png")

curves = api.read_dispersion(cfg)                  # a table: sta1, sta2, frequency_hz, c_kms, u_kms, ...
print(len(curves), "velocities, columns:", curves.dtype.names)
```

`quick/plot.py` is a longer example of the same kind.

## `methods/resolution/`: what a value of the model is the average of

After `quick/`, on its work folder:

```bash
bash examples/methods/resolution/run.sh /path/to/quick 8
```

![Averaging kernels and the averaged true model](methods/resolution/figures/resolution.png)

*(a, b) Averaging kernel of the node at the cross, 0.4 km deep, on a map (summed over depth) and in a section; the colour is
the weight relative to the largest. (d, e) The same for the node at 1 km. Grey lines: outlines of the structures. (c) Vs at
the cross. (f) Thickness and width of the kernels, medians of all nodes.*

No value of a tomographic model belongs to a point. The value at 0.4 km is an average over about 0.5 km of depth; the one
at 1 km over more than 2 km, so the model cannot tell where a structure at that depth begins or ends. Panel (c) is the
check: the true model averaged with the kernels agrees with SWANT to 0.07 km/s at every depth but the last, although both differ
from the true layers. **Do not interpret single layers below about 0.8 km here, nor the last node (2 km), which also takes
up what lies below it.**

SWANT's own figures and the table of all nodes are in `output/5_resolution/`.

## `methods/love/`: Love waves and Vsh

After `quick/`, whose depth nodes and starting model are used, as the
[tutorial](../docs/tutorial/love_waves.md) recommends:

```bash
bash examples/methods/love/run.sh /path/to/quick /path/to/love 8
```

The same array and model with records of the two horizontal channels. `swant init --wave love` is the only change in the
chain: `swant cc` turns the channels into the transverse direction of each pair, `swant disp` measures Love waves and
`swant inv` gives Vsh. `swant clean` warns that no azimuths are given; the channels here do point north and east.

![Love waves: measured against true velocities, recovery at each depth, true and recovered Vsh](methods/love/figures/love.png)

*(a) Measured against true phase velocity, every pair and frequency. (b) r and slope at each depth. (c–h) True and
recovered Vsh perturbation.*

The error of the phase velocities is 0.68 % (median), and the longest periods come out about 2 % slow. The model is good down
to 0.2 km (r 0.8) and weaker at 0.4 km (r 0.62). **Below 0.6 km do not trust it**: less than half of the amplitude is recovered, and only a trace of the pluton remains.
In this band Love waves do not sample as deep as Rayleigh waves; the Rayleigh model of the same array still shows the pluton
at 1 km.

## `methods/joint/`: Vsv and Vsh/Vsv

```bash
bash examples/methods/joint/run.sh /path/to/joint 8
```

Here Vsh and Vsv differ by +10 % in one circular area, over the basin, and by −10 % in another, across the fault zone,
both from the surface to 1 km. The example begins with correlations computed elsewhere: SAC files, written by
`methods/joint/make_correlations.py` from theory, with 2 % noise. For correlations of your own, use the same settings:
`swant init --correlations`, and `correlations.convention`, which states the sign convention.

Settings that differ from those of `swant init`, all in `methods/joint/run.sh`: `disp.fmax_hz: 4`, above which the ridge of the F-J
spectrum breaks up (`3_disp/figures/fj_reference.png`); `inv.grid_km: 0.7`, a third of the station spacing, instead
of the finer automatic grid; `plots.dpi: 150` to save time.

![Joint inversion: fit, Vsh/Vsv at depth, true and recovered Vsh/Vsv](methods/joint/figures/joint.png)

*(a) Misfit of the travel times of each wave inverted alone, of both with one Vs, and of both with Vsv and Vsh/Vsv. (b)
Vsh/Vsv against depth, medians of the two areas and of the rest. (c–h) True and recovered Vsh/Vsv.*

How to read it:

- One Vs cannot fit both waves (a). With Vsh/Vsv free, the misfit is nearly that of each wave alone. This is the evidence
  for anisotropy; look at it before the maps.
- Both areas are in the right place with the right size, to 0.03, down to 0.3 km (b, f).
- **Below that do not trust Vsh/Vsv.** The +10 % fades from 0.4 km on (g) and is gone at 0.75 km. The −10 % looks right down
  to 0.75 km but goes on below 1 km, where the true model has no anisotropy (h).
- Outside the areas the ratio is off by up to 0.03 where it should be 1. Thin layers that the waves cannot resolve
  look like anisotropy. With the narrower band of the quick example (up to 2 Hz) this error grows to about 0.1 at the
  surface, as large as the anisotropy itself. Differences of a few percent mean nothing here.

The first part of `swant joint` (one Vs for both waves) may end with `NOT CONVERGED: ... the bounds of Vs leave no update
that lowers the objective`: one Vs cannot fit both waves, and some nodes have reached `inv.vs_min_kms` or `inv.vs_max_kms`.

## `workflows/areal/` and `workflows/line/`: two full examples

```bash
bash examples/workflows/areal/run.sh /path/to/work_areal 8
bash examples/workflows/line/run.sh  /path/to/work_line  8
```

`workflows/areal/`: 100 stations, a 10 × 10 grid 1.5 km apart, each node moved at random. `workflows/line/`: 81 stations 0.20 km apart.
These are the runs behind the accuracy table of the [methods, section 9](../docs/methods/9_accuracy.md).
Each has two parts:

- **Part 1, layers only** (`scripts/models.txt`): 48 h of vertical records from point sources spread over a disk three times
  the radius of the array, with local noise, glitches, gaps and a station without records
  (`scripts/make_waveforms.py`). Then `swant init`, `clean`, `cc`, `disp`, against the true curves.
- **Part 2, layers and structures**: records through this model would need a 3-D wavefield simulation, so the correlations of
  the same pairs are computed from theory (`scripts/make_ccfs.py`). Then `swant disp`, `inv` and
  `checker --size 2.5`, against the true model.

Settings that differ from those of `swant init` are in `settings.yaml` of each, with the reason. The smoothing weight
of the line is the corner of its L-curve. The L-curve of the areal array has no sharp corner, and SWANT then recommends no
weight: 1.0 is where it bends most. To repeat it (71 min on 10 cores):

```bash
swant lcurve -c /path/to/work_areal/part2/config.yaml --weights 0.2 0.5 1 2 5
```

After `run.sh` the work folder holds `figures/` (five figures, by `workflows/chain_figures.py`), `score.txt` (the accuracy,
by `workflows/score.py`) and SWANT's own results in `part1/output/` and `part2/output/`.

| Figure | What it shows |
|---|---|
| `1_setup.png` | the noise sources of the first hour of part 1; the stations on the structures of part 2 |
| `2_raw_records.png` | raw records of part 1 and their spectra |
| `3_correlations.png` | correlations against distance in two bands, and beside the theoretical waveforms |
| `4_dispersion.png` | measured against true phase velocity c and group velocity U, parts 1 and 2 |
| `5_inversion.png` | true and recovered Vs, and the recovered checkerboard |

### Areal array

![Areal example: correlations](workflows/areal/figures/3_correlations.png)

*Part 1: (a, b) correlations against distance, with the group arrival of the true model; (c, d) waveforms beside theory.
From 1.5 to 4.5 Hz they agree (r 0.995). From 0.4 to 1.2 Hz they do not agree as well (r 0.66): some noise sources
are close to the stations, compared with these long wavelengths.*

![Areal example: dispersion](workflows/areal/figures/4_dispersion.png)

*Part 1 (a, b): velocities of every pair and the true fundamental mode. Part 2 (c, d): measured against true, every pair
and frequency; many of the points off the line are at frequencies where the first higher mode is as strong as the
fundamental.*

![Areal example: true and recovered model](workflows/areal/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation, and the recovered 2.5 km checkerboard, at three depths. Dashed: outlines of the
true structures; thin lines: cells of the input checkerboard.*

All structures are in place. Their amplitude is too small, 0.8 of the true one at the surface, 0.4 at 0.5–1 km and 0.3
at 1.5 km, because the smoothing spreads them; the checkerboard shows the same loss. Read positions from such a model, and
take amplitudes as lower limits.

### Line

![Line example: true and recovered section](workflows/line/figures/5_inversion.png)

*Part 2: (a) true section, (b) recovered, (c) recovered checkerboard.*

The basin and the fault zone are recovered. **The pluton is not**: a fast body appears below its true depth, and slow
ground on both sides of it that is not in the true model. The checkerboard looks good at the same depth (r 0.98 at 1 km), so
a good checkerboard does not prove a deep structure: its cells are the same from top to bottom, which is easier to recover than
a body that ends at some depth.

## Shared files

`scripts/` holds the true model, the synthesis of the data and the comparisons. `example.yaml` is the configuration that
`swant init` writes for the quick example, for reading. The figures of the documentation are drawn by
the scripts in `docs/scripts/`, whose first lines state what they need.
