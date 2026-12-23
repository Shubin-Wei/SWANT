# Examples

[中文](README.zh.md) | English

Two synthetic examples, an areal array (`areal/`, 100 stations: a 10 × 10 grid 1.5 km apart, each node moved at
random) and a line (`line/`, 81 stations 0.20 km apart). Run from the repository root. Results are written to the work folder’s
`figures/`, `part1/output/` and `part2/output/`:

```bash
bash examples/areal/run.sh /path/to/work_areal 8
bash examples/line/run.sh  /path/to/work_line  8
```

Allow several GB of free space for the raw recordings, results and temporary files, using the init estimates to check space.
The core argument controls waveform generation and subsequent processing; the scripts use auto for init.

Each run also writes `score.txt` in the work folder: the accuracy of the measurements (and, for part 2, of the
inversion and the checkerboard) against the known answer, computed by `scripts/score.py`; the table of
[methods, section 9](../docs/methods.md#9-accuracy-on-synthetic-data) is made of these numbers.

`example.yaml` is the annotated configuration referred to in the tutorial.

## Two parts

Each example has two parts: noise records are computed for a layered model, and correlations for paths through
3-D structures are synthesized directly to reduce simulation cost.

- **Part 1, the layered model** (velocity changing with depth only, `scripts/models.txt`, down to 3.2 km): 48 h of
  vertical noise records from point sources spread uniformly over a disk three times the array radius
  (`scripts/make_waveforms.py`; local noise, glitches, gaps and a station without records added), then
  `swant init`, `clean`, `cc`, `disp`. It shows the steps from raw records to dispersion curves, against the true
  curves.
- **Part 2, the model with structures** (`scripts/model3d.py`: a basin 30 % slower down to 0.6 km, a dipping fault
  zone 20 % slower down to 1.8 km, a buried pluton 15 % faster at 0.6–1.6 km): records through it would need a 3-D
  wavefield simulation, so the correlations of the same pairs are computed from theory (`scripts/make_ccfs.py`, noise
  from all directions), then `swant disp`, `inv`, `checker --size 2.5`. It shows the inversion against the true model.

The scripts initialize with prior phase velocities of 0.8–3.4 km/s. Other settings overriding init suggestions
are in each array’s `settings.yaml` (both set `plots.relief: null`). Areal: `inv.weight: 1.0` at the
sharpest bend of `swant lcurve` (159°, too blunt to be marked as a corner), `disp.fj_points` left at `null`; line: `disp.snr_min: 5`,
`inv.grid_km: 0.4` (twice the station spacing) and `inv.weight: 0.5`, at the corner of `swant lcurve`.

## The five figures (`figures/`, written by `scripts/chain_figures.py`)

| Figure | What it shows |
|---|---|
| `1_setup.png` | (a) the noise sources of the first hour of part 1 and the disk they come from; (b) the stations on the structures of part 2 |
| `2_raw_records.png` | part 1: 48 h of a raw record, 30 s of stations along the array, amplitude spectra |
| `3_correlations.png` | part 1 (`swant cc`) against distance in two bands with the true group arrival, and empirical vs. theoretical waveforms at five distances (Pearson `r`) |
| `4_dispersion.png` | measured against true: part 1 every pair's `c` and `U` with the true fundamental mode; part 2 the measured against the true value of every pair and frequency |
| `5_inversion.png` | part 2: true and recovered Vs perturbation (with true anomaly outlines and `r`, slope) and the recovered 2.5 km checkerboard with its input cells outlined; the perturbations are relative to the velocity outside the structures at the same depth, true or recovered |
| `workflow.png` | areal only: what each step does, one station pair (top) and all pairs (bottom) (the figure of the main README) |

The step folders in the work folder keep SWANT's own figures and logs (see the [tutorial](../docs/tutorial.md)).

Run times in earlier 8-core trials were about 40 min for the areal array and 20 min for the line; actual times depend on hardware and settings.

## Accuracy figures for the areal example

![Correlations of the areal example](areal/figures/3_correlations.png)

*Part 1 (`swant cc`): correlations against distance in two bands with the true group arrival, and empirical versus
theoretical waveforms at five representative distances (Pearson r).*

![Measured against true dispersion](areal/figures/4_dispersion.png)

*Measured phase and group velocities against truth. Part 1 includes the pair median, F-J reference and L1
band (the first higher mode is at least as strong as the fundamental in the correlation); part 2 compares
each pair and frequency with truth (±10% lines).*

![True and recovered model](areal/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation at three depths (true anomaly outlines dashed; r and slope above each
SWANT panel) and the recovered 2.5 km checkerboard at the same depths (input cells outlined).
See [Methods §9](../docs/methods.md#9-accuracy-on-synthetic-data) for accuracy statistics.*
