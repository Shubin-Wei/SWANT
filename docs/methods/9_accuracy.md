# 9. Accuracy on synthetic data

[中文](9_accuracy.zh.md) | English

The two full examples have a known answer, so every accepted value can be compared with the truth. This page gives the errors; what has been tested on measured data, and what has not, is in [section 10](10_tests.md).

The two [examples](../../examples/README.md) (`areal` and `line`, each in two parts) were run on the current code and scored
against their known answers by `examples/scripts/score.py`:

## Cross-correlation (`swant cc`, part 1)

Against the exact diffuse-field Green's function of the layered model, the
  distance-binned waveform correlation has median `r = 0.66` (IQR `0.61–0.72`, 116 bins) on the areal array and `0.64`
  (`0.60–0.72`, 80 bins) on the line at 0.4–1.2 Hz (affected by near-field sources inside the disk), rising to `0.995`
  (`0.99–1.00`, 49 bins) and `0.99` (`0.97–1.00`, 40 bins) at 1.5–4.5 Hz (`r <= 8 km`).

## Dispersion (`swant disp`)

Only accepted values count. Error: `|measured / true − 1|`; off by half a cycle:
  `|r / c − r / c_true| f >= 1/2`. The accepted values are classified using synthetic truth (errors reported as median and 95th percentile, P95; phase-time differences of at least half a cycle are counted as percentages):

- **within the premises**: values that belong to neither of the next two classes;
- **higher mode as strong** (`L1` in `score.txt` and in the figures): frequencies where the first higher mode is at least as strong in the correlation as the fundamental mode
    ([section 8](8_limits.md));
- **reference too far off** (`L4` in `score.txt`): of the other frequencies, phase values on pairs whose true phase velocity at the cycle anchor differs from the reference
    by more than `disp.reference_error`, or values at frequencies where true group velocity differs from the reference by more than
    `disp.group_window` ([section 5](5_dispersion.md), step 6).

| Set | c within premises: count, median / P95, ≥ half cycle | U within premises: count, median / P95 | c, higher mode as strong: count, median, ≥ half cycle | c, reference too far off: count, median, ≥ half cycle |
|---|---|---|---|---|
| areal, layered (example part 1) | 42 122, 0.16 % / 1.16 %, 0.00 % | 41 824, 1.02 % / 3.64 % | 1 201, 2.13 %, 0.00 % | 0 |
| line, layered (example part 1) | 49 879, 0.18 % / 1.01 %, 0.00 % | 48 631, 1.08 % / 3.81 % | 3 148, 1.23 %, 0.00 % | 0 |
| areal, structures (example part 2) | 88 873, 0.10 % / 1.39 %, 0.38 % | 104 763, 0.57 % / 2.59 % | 13 954, 1.37 %, 0.07 % | 2 755, 0.17 %, 11.65 % |
| line, structures (example part 2) | 50 056, 0.19 % / 1.62 %, 0.00 % | 52 602, 0.80 % / 4.10 % | 3 329, 1.83 %, 0.00 % | 586, 0.24 %, 0.00 % |

## Love waves (`data.wave: love`)

Correlations computed from the theory of [section 5b](5b_love_waves.md) for the layered model (Love and
  Rayleigh waves of equal power, noise of 10 % of the amplitude, true velocities from the independent program disba),
  then `swant disp`. Median / P95 error of c: 0.11 / 0.80 % on 50 stations of the areal array (Rayleigh waves from ZZ with
  the same settings and noise: 0.13 / 0.62 %) and 0.14 / 0.55 % on the line (0.18 / 0.73 %); of U: 0.80 / 1.76 % and
  0.89 / 1.86 % (0.91 / 2.51 % and 1.10 / 2.87 %). No value was off by half a cycle. From simulated records of 24 stations,
  a third with turned channels, through all steps: c 0.28 / 0.72 %, and the TT stacks correlate with the theory with a
  median coefficient of 0.995.

## Inversion (`swant inv`) and checkerboard (`swant checker`), part 2

The settings are `inv.weight: 1.0` on the areal array and `0.2`
  on the line, the corner of `swant lcurve` on the line and its sharpest, but blunt bend for the areal array. At the nodes with data, the correlation of the recovered with the true Vs perturbation is 0.87–0.91
  at 0–0.2 km, 0.65–0.81 at 0.3–0.5 km, 0.71–0.74 at 0.75–1.0 km and 0.62 at 1.5 km on the areal array. On the line,
  counting only nodes within half a horizontal grid spacing of its stations (the nodes beside it take their values from
  the smoothing), it is 0.85–0.96 at 0–0.4 km and 0.67–0.80 at 0.5–1.5 km: the basin and the fault zone are recovered,
  the buried pluton is not ([section 8](8_limits.md)). With the true phase velocities in place of the measured ones, at the same pairs
  and frequencies, it is 0.71–0.89 at 0.5–1.5 km (0.80–0.89 against 0.67–0.80 at 1.0–1.5 km): somewhat less than half of the loss at depth comes from
  the measurements, where the first higher mode mixes in, and the rest from the coverage of a single line and the smoothing. The 2.5 km checkerboard is recovered with a correlation of
  0.60–0.98 (areal) and 0.93–0.99 (line, the mean of its four phases), its amplitude by 11–83 % and 50–109 %.
