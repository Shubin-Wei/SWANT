# A line of 81 stations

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

## Result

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

The basin and the fault zone are recovered, with r 0.85–0.96 down to 0.4 km. The pluton at 0.6–1.6 km is not: a single line has too few long paths to fix the depth of a body there, and a fast patch appears below it. The checkerboard still looks good at this depth because its cells do not change with depth; [`--flip-depth`](../howto/checkerboard.md) tests that.

## See also

- [Assumptions and limitations](../limits.md)
- [Test the resolution with a checkerboard](../howto/checkerboard.md)
