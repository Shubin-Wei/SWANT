# A full areal array

[中文](areal.zh.md) | English

100 stations and two days of records, through every step, against a known answer. The numbers on the page about [accuracy](../accuracy.md) come from this example and from the [line](line.md).

| Data | Time | Memory | Disk |
|---|---|---|---|
| synthetic: 48 h of vertical records of 100 stations; correlations through a 3-D model | 21 min from the correlations on 8 cores; all of it 35 min on 14 cores | 2.7 GB | 3.5 GB |

## Run it

```bash
bash examples/workflows/areal/run.sh /path/to/work_areal 8
```

To repeat it from the measurements on, with the records and correlations of an earlier run, add `disp` as the third word.

The stations are a 10 × 10 grid 1.5 km apart, each node moved at random. The example has two parts:

- **Part 1, layers only** (`examples/scripts/models.txt`): 48 h of vertical records from point sources spread over a disk three times the radius of the array, with local noise, glitches, gaps and a station without records (`make_waveforms.py`). Then `swant init`, `clean`, `cc`, `disp`, against the true curves.
- **Part 2, layers and structures** (those of the [quick example](quick.md#the-true-model)): records through this model would need a 3-D wavefield simulation, so the correlations of the same pairs are computed from theory (`make_ccfs.py`), with the fundamental and the first higher mode. Then `swant disp`, `inv` and `checker --size 2.5`, against the true model.

Settings that differ from those of `swant init` are in `examples/workflows/areal/settings.yaml`, with the reason. The L-curve has no sharp corner, and SWANT then recommends no weight; 1.0 is where it bends most. To repeat it (71 min on 10 cores):

```bash
swant lcurve -c /path/to/work_areal/part2/config.yaml --weights 0.2 0.5 1 2 5
```

After `run.sh` the work folder holds `figures/` (the five below, by `chain_figures.py`), `score.txt` (the errors, by `score.py`) and SWANT's own results in `part1/output/` and `part2/output/`.

## What you should see

![Noise sources, stations and structures of the areal example](../../examples/workflows/areal/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1 and the disk they come from; (b) the stations on the structures of part 2.*

![Raw records of the areal example](../../examples/workflows/areal/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the array, amplitude spectra.*

![Correlations of the areal example](../../examples/workflows/areal/figures/3_correlations.png)

*Part 1: (a, b) correlations against distance, with the group arrival of the true model; (c, d) waveforms beside theory. From 1.5 to 4.5 Hz they agree (r 0.995). From 0.4 to 1.2 Hz they do not agree as well (r 0.66): some noise sources are close to the stations, compared with these long wavelengths.*

![Measured against true dispersion, areal example](../../examples/workflows/areal/figures/4_dispersion.png)

*Part 1 (a, b): velocities of every pair and the true fundamental mode. Part 2 (c, d): measured against true, every pair and frequency; many of the points off the line are at frequencies where the first higher mode is as strong as the fundamental.*

![True and recovered model, areal example](../../examples/workflows/areal/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation, and the recovered 2.5 km checkerboard, at three depths. Dashed: outlines of the true structures; thin lines: cells of the input checkerboard.*

All structures are in place. Their amplitude is too small, 0.8 of the true one at the surface, 0.4 at 0.5–1 km and 0.3 at 1.5 km, because the smoothing spreads them; the checkerboard shows the same loss.

## What not to trust

- The amplitudes: take them as lower limits, and read positions from such a model.
- The ground as easy as this. The waves of part 2 run along straight paths and do not bend or scatter; real data are harder.

**See also**: [accuracy](../accuracy.md) · [limits](../limits.md) · [tutorial](../tutorial.md) · [smoothing weight and checkerboard](smoothing.md)
