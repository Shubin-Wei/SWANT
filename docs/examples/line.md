# A full line

[中文](line.zh.md) | English

The same as the [areal example](areal.md) for a line of 81 stations 0.20 km apart. A line gives a section below itself and nothing beside it.

| Data | Time | Memory | Disk |
|---|---|---|---|
| synthetic: 48 h of vertical records of 81 stations over 16 km; correlations through a 3-D model | 19 min from the correlations on 8 cores; all of it 30 min on 14 cores | 0.9 GB | 2.5 GB |

## Run it

```bash
bash examples/workflows/line/run.sh /path/to/work_line 8
```

To repeat it from the measurements on, add `disp` as the third word. The two parts, the scripts and the files written are those of the [areal example](areal.md#run-it); `swant init` gets `--array line`. The settings that differ are in `examples/workflows/line/settings.yaml`. The smoothing weight, 0.2, is the corner of the L-curve.

## What you should see

![Noise sources, stations and structures of the line example](../../examples/workflows/line/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1; (b) the stations on the structures of part 2.*

![Raw records of the line example](../../examples/workflows/line/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the line, amplitude spectra.*

![Correlations of the line example](../../examples/workflows/line/figures/3_correlations.png)

*Part 1: correlations against distance in two bands with the true group arrival, and waveforms beside theory at five distances (r 0.99 at 1.5–4.5 Hz, 0.64 at 0.4–1.2 Hz).*

![Measured against true dispersion, line example](../../examples/workflows/line/figures/4_dispersion.png)

*Measured against true velocities, as for the areal array.*

![True and recovered model, line example](../../examples/workflows/line/figures/5_inversion.png)

*Part 2: (a) true section, (b) recovered, (c) recovered checkerboard.*

The basin and the fault zone are recovered, with r 0.85–0.96 down to 0.4 km and 0.67–0.79 at 0.5–1.5 km.

## What not to trust

- **The pluton is not recovered.** A fast body appears below its true depth, and slow ground on both sides of it that is not in the true model.
- A good checkerboard as proof of a deep structure. It looks good at the same depth (r 0.98 at 1 km): its cells are the same from top to bottom, which is easier to recover than a body that ends at some depth.
- Anything beside the line.

**See also**: [accuracy](../accuracy.md) · [limits](../limits.md) · [Test the resolution with a checkerboard](../howto/checkerboard.md)
