# Set or update the reference curve

[中文](reference.zh.md) | English

## What it does

The reference curve tells `swant disp` where to look for the arrival of each pair and which cycle of the phase is the right one. By default it is picked on the F-J spectrum of your array. This page is about the other ways: guide points, a model, or a curve of your own.

## When to use it

- The automatic pick is on the wrong ridge: give guide points ([tutorial, step 3](../tutorial/3_dispersion.md#look-at-the-results-in-this-order)).
- F-J is clear over only part of the band, and you want to measure beyond it: use the model of a first inversion.
- F-J shows no usable ridge: use a trusted 1-D model or a curve picked by hand.
- One curve does not suit all pairs. For a line this is done by default (`disp.fj_window_wavelengths`); for an areal array with strong lateral changes a 3-D model can be the reference, once.
- Not to improve the fit: a reference taken from the latest model again and again pulls the measurements towards that model.

## How to run it

**From a first inversion.** Restrict the reference to the clear band (`disp.fj_band_hz`) and complete the first inversion. Copy `output/4_inv/data/start_model.csv` to a file beside the configuration, outside `output_dir`:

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

You can also supply a trusted external 1-D Vs model, or a manually picked phase-velocity curve with `reference: file`. See [Input and output files](../files.md#reference-files-for-swant-disp) for file formats. Use a saved copy of the 3-D `vs_model.csv` as a model reference at most once, when strong lateral variation makes a 1-D reference unsuitable for some pairs. Use consistent `inv.vp_vs_ratio` settings for the model reference and inversion ([methods, section 4](../methods/4_reference.md)). Remeasure, inspect the new dispersion, then rerun inversion and resolution tests.

**From the parts of an array on very different ground.** Where one part of an areal array stands on bedrock and another on sediments, the F-J spectrum of the whole array has no ridge that suits both. Divide the array:

1. Choose parts whose ground is about the same, overlapping, each at least as wide as the longest wavelength you want from it. Give each a station list and a configuration of its own and run it as far as `swant inv`. Look at `fj_reference.png` of each part.
2. Write the 1-D model of each part (`4_inv/data/start_model.csv`), interpolated to common depths, at the centre of the part, and interpolate between the centres to a regular grid of longitude and latitude that covers the array. The file has the columns `lon,lat,depth_km,vs_kms`, with every depth at every node.
3. Use this file as `reference_file` for the whole array.

On open records of 227 stations over 13 × 10 km, bedrock in the north-west and sediments elsewhere, 1240 of 26 106 pairs had a phase velocity of the Rayleigh waves with one reference. With curves from 99 overlapping circles (radius 1.5–5 km, smaller for higher frequencies) made into a 3-D model there were 5724, and 7198 after one more pass with the model of the inversion.

## What to look at

- `3_disp/figures/fj_reference.png`: the black curve lies on the ridge of the fundamental mode wherever the ridge is visible, also with a model or a curve as reference.
- `3_disp/figures/reference_check.png`: the reference stays within the grey limit around the curve from the group velocities ([what this check finds and what it cannot find](../methods/4_reference.md#check-against-the-group-velocities)).
- The log line `against the previous dispersion.csv`: the share of the phase travel times that moved by more than half a period. Many of them mean that the cycle count depends on the reference.

## Limits

- The cycle count allows for an error of the reference of `disp.reference_error`, 10 % by default. Pairs that cross a strong anomaly can be farther off ([Limits](../limits.md#cycle-counts-on-paths-through-strong-anomalies)).
- A 3-D model as reference helped on a synthetic areal array. On a line it raised the share of wrong values, on the pairs farthest from the reference, from about 5 % to 60 %.
- A reference that is wrong at the lowest frequencies can pass the check against the group velocities.

## See also

- Example: [The reference curve: right, wrong, from a model](../examples/reference.md)
- Principle: [methods section 4](../methods/4_reference.md)
- File formats: [Input files](../files.md#reference-files-for-swant-disp)
- Settings: [Parameters](../parameters.md#disp-step-3)
