# Tests

[中文](tests.zh.md) | English

Travel times can be fitted by many models. These commands show which parts of a model the data decide. Run them after `swant inv`.

## Smoothing weight

`inv.weight` decides how smooth the model is. `swant lcurve` inverts the data with several weights and plots the roughness of the model against the misfit, the L-curve.

```bash
swant lcurve -c my.yaml                                 # seven weights from 0.02 to 2
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # your own, at least three
```

![Roughness of the model against the misfit for several weights](../figures/features/smoothing_weight.svg)

*L-curve of the [dense array](../tutorials/dense.md). The numbers are the weights.*

Choose a weight near the corner. Smaller weights make the model rougher and hardly improve the fit; larger ones fit the data worse. Here the corner lies at 0.2, and the default of 0.15 is close to it. `log.txt` names the corner where there is a clear one. Set the weight and invert again:

```yaml
inv:
  weight: 0.2
```

:::{tip}
Structures that appear with all weights near the corner can be interpreted. Choose the weight before the other tests, which use it. The command takes as long as one inversion for each weight.
:::

## Starting models

The inversion improves a starting model until the travel times fit. Where the data say little, the result stays near the start. `swant starts` inverts the same data from three other starting models: 10 % faster, 10 % slower, and one that increases linearly with depth.

```bash
swant starts -c my.yaml
swant starts -c my.yaml --change 20      # 20 % instead of 10 %
```

![Starting models and final models](../figures/features/starting_models.svg)

*Left: the starting models. Right: the mean velocity of each final model.*

Where the final models agree, the data decide the velocity. In this example the starting models differ by 7–19 % (standard deviation) and the final ones by less than 4 %. Below 4 km the final models part again. The numbers are in `output/5_starts/data/starts.csv`, the misfits in `fits.csv`.

:::{note}
The velocity of the half-space is not inverted, so the models always part near the bottom. If one final model fits clearly worse, its inversion has not converged; compare the others.
:::

## Low-velocity layers

`log.txt` of `swant inv` tells whether the average dispersion curve needs a velocity that decreases with depth. A curve that does not need such a layer does not exclude it either: the starting model is smoothed over depth, and a thin layer leaves little trace in the curve.

If boreholes or the geology suggest a low-velocity layer, test it with a starting model that contains it:

1. Keep the first result: `cp -r output/4_inv first_inv`.
2. Copy `first_inv/data/start_model.csv` to `layer.csv`, and lower Vs in the depth range of the layer.
3. Set `inv.start_model_file: layer.csv` and run `swant inv` again.
4. Compare the misfits of the two runs in `data/residuals.csv`.

If the run with the layer fits better, the data support it. If both fit equally well and the models stay different, the dispersion curves cannot decide.

## Checkerboard

`swant checker` puts a pattern of fast and slow cells into the model, computes the travel times along the paths of the data, adds noise and inverts them. Where the pattern comes back, the paths can resolve structures of this size.

```bash
swant checker -c my.yaml --size 3                      # cells of 3 km
swant checker -c my.yaml --size 3 --flip-depth 0.5     # the pattern reverses at 0.5 km
swant checker -c my.yaml --size 3 --waves              # travel times from the wave equation
swant checker -c rayleigh.yaml --size 3 --joint        # of the joint inversion
```

![Checkerboard with cells of 3 km](../figures/dense/checker.svg)

*Input pattern and the recovered pattern at six depths, with the share of the amplitude that is recovered.*

Choose cells as wide as the structures to be interpreted, and at least twice the grid spacing (`grid:` in `4_inv/log.txt`).

:::{note}
- The smoothing over depth alone can bring the pattern back at depths that the data do not reach. `--flip-depth` shows whether the depths are told apart. For a line of stations the pattern reverses with depth by default.
- With rays, cells narrower than about two wavelengths come back better than they would in reality. Use `--waves` for them.
- The test takes the measurements as correct. It does not replace a look at the dispersion curves.
:::

## One anomaly

These tests take the final model instead of a checkerboard. Give the anomaly as a box: west, east, south and north in degrees, top and bottom in km.

```bash
swant checker -c my.yaml --only    104.945 105.0 34.975 35.045 1.5 4
swant checker -c my.yaml --without 104.945 105.0 34.975 35.045 1.5 4
```

**`--only`** keeps the anomaly and removes everything else. It shows how much of the anomaly the data can bring back, and where it is smeared to.

![True and recovered model with one anomaly](../figures/features/recovery.svg)

*The granite of the dense array between 1.5 and 4 km. At 2 km it comes back almost completely; at 1 km, above the box, a weak trace appears.*

**`--without`** removes the anomaly and keeps everything else. If it comes back although it is not in the true model, it is produced by the structures around it and must not be interpreted.

`box.csv` gives the mean change of Vs in the box before and after the test. `--recover` uses the whole final model; it nearly always comes back well, so it proves little.

## Averaging kernels and errors

Every value of a model is an average over some width and depth. `swant resolution` computes this average for the nodes of the model, and with `--errors` the standard deviation of Vs.

```bash
swant resolution -c my.yaml --errors
```

![Averaging kernels at three depths](../figures/features/averaging_kernels.svg)

*Averaging kernels of one place, one row for each depth: on a map (left) and in a section (right). The value at the cross is an average over the coloured volume. Blue: horizontal resolution length and thickness.*

In this example the value at 0.4 km comes from a thin layer around that depth, and the value at 4 km mostly from 2–4 km.

`output/5_resolution/data/resolution.csv` gives for each node the resolution length, the depth and the thickness of the kernel, and the standard deviation. The maps are explained in the [tutorial](../tutorials/regional.md#resolution-and-errors).

:::{note}
- To compare the model with a borehole, average the log over the depths of the kernel. Average 1/(ρVs²), not Vs.
- Errors shared by all pairs, such as a wrong reference curve, are not included in the standard deviation.
- The memory grows with the square of the number of travel times: about 4 GB for 21,800.
:::

## Before interpreting a structure

1. It is wider than the resolution length and wider than about one wavelength.
2. Its change of Vs is larger than two standard deviations.
3. It stays when the smoothing weight or the starting model changes.
4. It appears in the [velocity maps](dispersion.md#phase--and-group-velocity-maps) of several neighbouring periods.

The methods are explained in the manual, [Resolution and errors](../manual/7_resolution.md).
