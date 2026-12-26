# An areal array of 100 stations

[中文](areal.zh.md) | English

An areal array of 100 stations with two days of records, taken through every step and compared with the known model.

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

Settings that differ from those of `swant init` are in `examples/workflows/areal/settings.yaml`, with the reason.

After `run.sh` the work folder holds `figures/` (the five below, by `chain_figures.py`), `score.txt` (the comparison with the known model, by `score.py`) and SWANT's own results in `part1/output/` and `part2/output/`.

## Result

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

All structures are in place. Smoothing lowers their amplitude, to 0.8 of the true one at the surface and 0.3–0.4 at 0.5–1.5 km, and the checkerboard shows the same loss: with your own data it tells you how much to expect.

## See also

- [Assumptions and limitations](../limits.md)
- [Tutorial](../tutorial.md)
- [Smoothing weight and checkerboard](smoothing.md)
