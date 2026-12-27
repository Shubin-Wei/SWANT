# Reference curve

[中文](reference_curve.zh.md) | English

`swant disp` picks its reference curve on the F-J spectrum of the array ([Measure dispersion](../tutorial/dispersion.md#reference-curve)). This page shows what to do when the curve does not follow the fundamental mode.

![F-J spectrum with the reference curve](../figures/gallery/reference_curve.svg)

*F-J spectrum of 36 stations with the reference curve (black). The curve has to follow the lowest continuous ridge, the fundamental mode; the patches above 1.5 Hz come from the wide spacing of the stations. Blue: the longest wavelength the array measures.*

## Commands

| Situation | What to do |
|---|---|
| The curve leaves the ridge at the end of the band, or rises where there is no ridge | end the band there: `disp.fj_band_hz` |
| The curve is on a wrong ridge | give points on the right one: `disp.fj_points` |
| No ridge can be used | give a 1-D Vs model or a curve: `disp.reference` |

```yaml
disp:
  fj_band_hz: [0.4, 2.0]                     # Hz
  fj_points: [[0.5, 2.4], [1.0, 1.6]]        # [Hz, km/s], near the ridge
```

```yaml
disp:
  reference: model                           # a 1-D Vs model; "file": a phase-velocity curve
  reference_file: reference_model.csv
```

```bash
swant disp -c my.yaml
```

The model of a first inversion can serve as the reference of a second measurement: copy `4_inv/data/start_model.csv` out of the output folder. Such a model holds only at the frequencies it was fitted to, listed in `4_inv/data/start_fit.csv`. Keep the measurement within them (`disp.fmin_hz`, `disp.fmax_hz`): beyond them its curve is a guess, and the cycle counts would follow it. The formats of the files are in [Files](../files.md#reference-files-for-swant-disp).

The example measures the same data with three reference curves (40 s with 8 cores):

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```

| Reference curve | Phase velocities accepted | Median error |
|---|---|---|
| from the F-J spectrum | 4275 | 0.59 % |
| from the 1-D model of the first inversion | 4299 | 0.53 % |
| up to 20 % too fast around 1.2 Hz | 2683 | 0.71 % |

## In parts of an array

Where one part of the array stands on rock and another on sediments, give a 3-D model as the reference:

1. Divide the array into overlapping parts of similar ground, each at least as wide as the longest wavelength. Run each to `swant inv` with its own station table and configuration.
2. Interpolate the 1-D models of the parts (`4_inv/data/start_model.csv`) to common depths and then between the centres of the parts, on a regular grid.
3. Write them as a table with the columns `lon,lat,depth_km,vs_kms` and give it as `reference_file`.

For a line the reference already changes along the line.

## Notes

- The reference decides only how many whole cycles lie between two stations. It may be wrong by up to 10 % (`disp.reference_error`).
- The accepted velocities always lie near the reference, also near a wrong one. Only the ridge of the F-J spectrum and the group velocities (`reference_check.csv`) test it.
- Many values rejected as `cycle_ambiguous` in `log.txt` point to a wrong reference.
- Update the reference once. Repeated updates pull the measurements towards the model.

[Manual](../manual/4_array_spectrum.md) · [Parameters](../parameters.md#disp-step-3)
