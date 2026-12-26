# Lines

[中文](line.zh.md) | English

Stations along a line give a vertical section below them, and nothing beside it. This page shows what is particular to lines, on 81 stations 0.20 km apart. The steps themselves are those of the [tutorial of your wave](../tutorial.md).

## What is particular

- The reference curve changes along the line. Each pair has that of its own part (`disp.fj_window_wavelengths`).
- The direction of the noise cannot be determined from a line. The [correction for noise from one side](../howto/noise_direction.md) and the [search for noise sources](../howto/noise_sources.md) need an areal array.
- All paths run along the line, so a structure beside it is drawn into the section.
- Few pairs are long, so the deep part of the section rests on little data.

## Settings

Tell `swant init` that the stations form a line:

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --array line
```

The example changes these of its suggestions:

| Setting | Value | Reason |
|---|---|---|
| `disp.snr_min` | 5 | each pair has the reference of its own part of the line |
| `inv.grid_km` | 0.4 | twice the station spacing; the automatic grid would be finer than the stations |
| `inv.weight` | 0.2 | the corner of the L-curve |

## Run the example

| Data | Time | Memory | Disk |
|---|---|---|---|
| synthetic: 48 h of vertical records of 81 stations over 16 km; correlations through a 3-D model | 19 min from the correlations on 8 cores; all of it 30 min on 14 cores | 0.9 GB | 2.5 GB |

```bash
bash examples/workflows/line/run.sh ../swant_line 8
```

Add `disp` as a third word to repeat an earlier run from the measurements on. The two parts and the files written are those of the [areal example](areal.md#run-the-example).

![Noise sources, stations and structures of the line example](../../examples/workflows/line/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1. (b) The stations on the structures of part 2.*

![Raw records of the line example](../../examples/workflows/line/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the line, amplitude spectra.*

## Compared with the true model

![Correlations of the line example](../../examples/workflows/line/figures/3_correlations.png)

*Part 1: correlations against distance in two bands with the true group arrival, and waveforms beside theory. r is 0.99 at 1.5–4.5 Hz and 0.64 at 0.4–1.2 Hz.*

![Measured against true dispersion, line example](../../examples/workflows/line/figures/4_dispersion.png)

*Measured against true velocities, as for the areal array.*

The median error of the phase velocities is 0.19 % from the records (part 1) and 0.21 % through the structures (part 2); that of the group velocities is 1.1 % and 0.8 %.

![True and recovered model, line example](../../examples/workflows/line/figures/5_inversion.png)

*Part 2: (a) true section, (b) recovered, (c) recovered checkerboard.*

| Depth (km) | 0 | 0.2 | 0.3 | 0.4 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|---|
| Correlation with the truth | 0.96 | 0.96 | 0.92 | 0.85 | 0.72 | 0.76 | 0.67 | 0.79 |
| Share of the amplitude (slope) | 1.00 | 0.97 | 0.77 | 0.83 | 1.12 | 0.92 | 0.60 | 0.88 |

*SWANT 4.0.0.*

The basin and the fault zone are recovered. The pluton at 0.6–1.6 km is not: a single line has too few long paths to fix the depth of a body there, and a fast patch appears below it. The checkerboard still looks good at this depth, because its cells do not change with depth. [`--flip-depth`](../howto/checkerboard.md) tests that.

## See also

- [Rayleigh waves: 3-D Vs](rayleigh.md), [Love waves: 3-D Vsh](love.md)
- [Checkerboard](../howto/checkerboard.md)
- [Assumptions and limitations](../limits.md)
