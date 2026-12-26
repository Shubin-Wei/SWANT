# Set or update the reference curve

[中文](reference.zh.md) | English

The reference curve tells `swant disp` where to look for the arrival of each pair and which cycle of the phase to take. By default it is picked on the F-J spectrum of your array. This page shows the other ways.

**Where it belongs:** `swant disp`, when the black line in `fj_reference.png` does not follow the fundamental mode; both waves.

## When to use it

| Situation | What to do |
|---|---|
| The curve is on the wrong ridge | give guide points ([Measure dispersion](../tutorial/3_dispersion.md#check-the-reference-curve)) |
| The ridge is clear over part of the band only | use the model of a first inversion |
| There is no usable ridge | use a trusted 1-D model, or a curve picked by hand |
| The ground differs strongly within an areal array | take the reference in parts |

For a line array the reference already changes along the line (`disp.fj_window_wavelengths`).

## Run it

### From the model of a first inversion

Limit the reference to the clear part of the band with `disp.fj_band_hz` and run through to `swant inv`. Copy the starting model out of the output folder and name the copy:

```bash
cp output/4_inv/data/start_model.csv reference_model.csv
```

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

```bash
swant disp -c my.yaml
```

Any 1-D Vs model works in the same way. For a phase-velocity curve use `reference: file`. The formats are in [Files](../files.md#reference-files-for-swant-disp).

### In parts of an array

Where one part of the array stands on bedrock and another on sediments, one curve does not suit both.

1. Divide the array into overlapping parts of similar ground, each at least as wide as the longest wavelength you want from it. Run each part to `swant inv` with its own station table and configuration.
2. Interpolate the 1-D models of the parts (`4_inv/data/start_model.csv`) to common depths, and then between the centres of the parts to a regular grid. The file has the columns `lon,lat,depth_km,vs_kms`, with every depth at every node.
3. Use this file as `reference_file` for the whole array.

## Look at the result

- `3_disp/figures/fj_reference.png`: the black line follows the ridge of the fundamental mode wherever the ridge is visible.
- `3_disp/figures/reference_check.png`: the reference stays within the grey limit around the curve from the group velocities.
- `3_disp/log.txt`, the line `against the previous dispersion.csv`: the share of phase travel times that moved by more than half a period. A large share means that the cycle count depends on the reference.

## Compared with the true velocities

The example measures the data of the [quick start](../quickstart.md) three times: with the curve from the F-J spectrum, with a curve up to 20 % too fast around 1.2 Hz, as if a wrong ridge had been picked, and with the 1-D model of the first inversion (40 s on 8 cores):

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```

![Three reference curves against the group velocities, and the errors measured with them](../../examples/methods/reference/figures/reference.png)

*(a–c) The reference (red) and the phase velocities that follow from the measured group velocities (black), with the difference allowed (grey). (d–f) Error of every phase velocity measured with it.*

| Reference | Phase velocities | Median error |
|---|---|---|
| from the F-J spectrum | 4275 | 0.59 % |
| too fast around 1.2 Hz | 2683 | 0.71 % |
| 1-D model of the first inversion | 4299 | 0.53 % |

*SWANT 4.0.0.*

The wrong curve leaves the grey band, and `swant disp` prints a warning. Its main effect is that values with a doubtful cycle count are rejected: when many pairs are rejected as `cycle_ambiguous`, check the reference first.

## Notes

- Update the reference once. Taking it from the latest model again and again pulls the measurements towards that model.
- The cycle count allows for an error of the reference of 10 % (`disp.reference_error`). Pairs that cross a strong anomaly can differ by more.
- Use a 3-D model as reference for areal arrays only.
- Keep `inv.vp_vs_ratio` the same for the reference model and the inversion.

## See also

- [Background: phase and group velocity](../basics/3_phase_and_group.md)
- Method: [Methods 4](../methods/4_reference.md)
- Settings: [Parameters](../parameters.md#disp-step-3)
