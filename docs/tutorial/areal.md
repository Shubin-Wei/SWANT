# Areal arrays

[中文](areal.zh.md) | English

Stations spread over an area give a 3-D model. This page shows what is particular to such arrays, on 100 stations with two days of records. The steps themselves are those of the [tutorial of your wave](../tutorial.md).

## What is particular

- The direction of the noise can be seen (`2_cc/figures/noise_direction.png`), and [noise from one side](../howto/noise_direction.md) corrected.
- One reference curve serves the whole array. Where one part stands on rock and another on sediments, [take it in parts](../howto/reference.md#in-parts-of-an-array).
- Paths cross at many angles, so the horizontal resolution is about the station spacing where the wavelength allows it.
- The longest pairs set the depth: waves up to half the longest distance can be measured, and they sense the ground to about a third to a half of their length ([Designing an array](../basics/7_array_design.md)).

## Settings

`swant init` needs no option for an areal array. Of its suggestions the example changes two:

| Setting | Value | Reason |
|---|---|---|
| `inv.weight` | 1.0 | the sharpest bend of the L-curve; it is too blunt for SWANT to mark it |
| `plots.relief` | `null` | the place is invented, so there is no terrain to draw |

## Run the example

| Data | Time | Memory | Disk |
|---|---|---|---|
| synthetic: 48 h of vertical records of 100 stations; correlations through a 3-D model | 21 min from the correlations on 8 cores; all of it 35 min on 14 cores | 2.7 GB | 3.5 GB |

```bash
bash examples/workflows/areal/run.sh ../swant_areal 8
```

Add `disp` as a third word to repeat an earlier run from the measurements on. The stations are a 10 × 10 grid 1.5 km apart, each node moved at random. The example has two parts:

- **Part 1, layers only.** 48 h of vertical records from point sources over a disk three times the radius of the array, with local noise, glitches, gaps and a station without records. It tests everything from the records to the velocities.
- **Part 2, layers and structures**, those of the [quick start](../quickstart.md#the-true-model). The correlations are computed from theory, with the fundamental and the first higher mode. It tests the measurement and the inversion.

The folder then holds five figures in `figures/`, the comparison with the known model in `score.txt`, and SWANT's results in `part1/output/` and `part2/output/`.

![Noise sources, stations and structures of the areal example](../../examples/workflows/areal/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1 and the disk they come from. (b) The stations on the structures of part 2.*

![Raw records of the areal example](../../examples/workflows/areal/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the array, amplitude spectra.*

## Compared with the true model

![Correlations of the areal example](../../examples/workflows/areal/figures/3_correlations.png)

*Part 1: (a, b) correlations against distance, with the group arrival of the true model. (c, d) Waveforms beside theory.*

From 1.5 to 4.5 Hz the correlations agree with theory (r 0.995), from 0.4 to 1.2 Hz less well (r 0.66): compared with these long wavelengths some noise sources are close to the stations.

![Measured against true dispersion, areal example](../../examples/workflows/areal/figures/4_dispersion.png)

*(a, b) Part 1: velocities of every pair and the true fundamental mode. (c, d) Part 2: measured against true, every pair and frequency.*

| Error of the accepted values | Phase velocity, median | 95 % within | Group velocity, median |
|---|---|---|---|
| Part 1, from records | 0.17 % | 1.7 % | 1.0 % |
| Part 2, through the structures | 0.12 % | 2.4 % | 0.6 % |

Many of the points off the line in part 2 are at frequencies where the first higher mode is as strong as the fundamental.

![True and recovered model, areal example](../../examples/workflows/areal/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation, and the recovered 2.5 km checkerboard, at three depths. Dashed: outlines of the true structures.*

| Depth (km) | 0 | 0.2 | 0.3 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation with the truth | 0.91 | 0.87 | 0.81 | 0.65 | 0.71 | 0.74 | 0.63 |
| Share of the amplitude (slope) | 0.84 | 0.70 | 0.55 | 0.42 | 0.45 | 0.40 | 0.31 |

*SWANT 4.0.0.*

All structures are in place. Smoothing lowers their strength, to 0.8 of the true one at the surface and 0.3–0.4 at 0.5–1.5 km, and the checkerboard shows the same loss. With your own data, where the truth is unknown, the checkerboard tells you how much to expect.

## See also

- [Rayleigh waves: 3-D Vs](rayleigh.md), [Love waves: 3-D Vsh](love.md)
- [Smoothing weight](../howto/smoothing_weight.md), [Checkerboard](../howto/checkerboard.md)
- [Assumptions and limitations](../limits.md)
