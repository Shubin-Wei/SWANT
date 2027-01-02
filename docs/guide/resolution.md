# 8. Resolution and errors

[中文](resolution.zh.md) | English

Travel times can be fitted by many models. These commands show which parts of a model the data decide. Run them after `swant inv`.

## Checkerboard

`swant checker` tests which structures the data can resolve. It puts a pattern of fast and slow cells into the model, computes the travel times along the paths of the data, adds noise and inverts them.

```bash
swant checker -c yellowstone.yaml --size 150
```

![Checkerboard with cells of 150 km](../figures/regional/checker.svg)

*Input pattern and the recovered pattern at six depths, with the share of the amplitude that is recovered.*

Cells of 150 km are recovered with 91 % of their amplitude at the surface and 40 % at 75 km. Real structures of this size are therefore weakened at depth in the same way.

Choose cells as wide as the structures to be interpreted, and at least twice the grid spacing (`grid:` in `4_inv/log.txt`). Other tests:

```bash
swant checker -c my.yaml --size 3 --flip-depth 0.5     # the pattern reverses at 0.5 km
swant checker -c my.yaml --size 3 --waves              # travel times from the wave equation
swant checker -c rayleigh.yaml --size 3 --joint        # of the joint inversion
```

:::{note}
- The smoothing over depth alone can bring the pattern back at depths that the data do not reach. `--flip-depth` shows whether the depths are told apart. For a line of stations the pattern reverses with depth by default.
- With rays, cells narrower than about two wavelengths come back better than they would in reality. Use `--waves` for them.
- The test takes the measurements as correct. It does not replace a look at the dispersion curves.
:::

## Resolution length and standard deviation

`swant resolution` computes the distance over which the model averages, and with `--errors` the standard deviation of Vs.

```bash
swant resolution -c yellowstone.yaml --errors
```

![Resolution length at six depths](../figures/regional/resolution_length.svg)

*Horizontal resolution length.*

![Standard deviation of Vs at six depths](../figures/regional/errors.svg)

*Standard deviation of Vs.*

The resolution length grows from 43 km at the surface to 71 km at 75 km depth. Waves do not resolve structures narrower than about one wavelength either, and the wavelength is 190 km at 50 s. The standard deviation is about 1 % at most places. It does not include errors shared by all pairs, such as a wrong reference curve.

## Averaging kernels

Every value of a model is an average over some width and depth. The averaging kernel shows the volume; `swant resolution` computes it for the nodes of the model.

![Averaging kernels at three depths](../figures/features/averaging_kernels.svg)

*Averaging kernels of one place at three depths, on a map (top) and in a section (bottom). The value at the cross is an average over the coloured volume. Blue: horizontal resolution length and thickness.*

In this example the value at 0.4 km comes from a thin layer around that depth, and the value at 3 km mostly from 1.5–4 km.

`output/5_resolution/data/resolution.csv` gives for each node the resolution length, the depth and the thickness of the kernel, and the standard deviation.

:::{note}
- To compare the model with a borehole, average the log over the depths of the kernel. Average 1/(ρVs²), not Vs.
- The memory grows with the square of the number of travel times: about 4 GB for 21,800.
:::

## One anomaly

Use this test when the model shows a body and you want to know whether the data really see it. `--only` keeps this body, removes everything else, computes the travel times along the real paths and inverts them. If the body comes back at the same place with the same size and strength, the paths can image it.

Give the body as a box: west, east, south and north in degrees, top and bottom in km.

```bash
swant checker -c my.yaml --only    104.945 105.0 34.975 35.045 0.3 4
swant checker -c my.yaml --without 104.945 105.0 34.975 35.045 0.3 4
```

![True and recovered model with one anomaly](../figures/features/recovery.svg)

*The granite of the [example](../examples/basin_fault.md), 0.3–4 km deep, along a section from west to east: the model of the test (top) and what the inversion makes of it (bottom).*

The body comes back at the right place. It keeps its strength down to about 2 km; its edges are blurred. The maps at several depths are in `maps.png`.

`--without` is the opposite test: it removes the body and keeps everything else. If a body still appears there, the structures around it produce it, and it must not be interpreted.

`box.csv` gives the mean change of Vs in the box before and after the test. `--recover` uses the whole final model; it nearly always comes back well, so it proves little.

## Smoothing weight

`inv.weight` decides how smooth the model is. `swant lcurve` inverts the data with several weights and plots the roughness of the model against the misfit, the L-curve.

```bash
swant lcurve -c my.yaml                                 # seven weights from 0.02 to 2
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # your own, at least three
```

![Roughness of the model against the misfit for several weights](../figures/features/smoothing_weight.svg)

*L-curve of a [dense array](../examples/basin_fault.md). The numbers are the weights. Red: the corner.*

Choose a weight near the corner. Smaller weights make the model rougher and hardly improve the fit; larger ones fit the data worse. Here the corner lies at 0.2, and the default of 0.15 is close to it. Set the weight and invert again:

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

Where the final models agree, the data decide the velocity. In this example the starting models differ by 7–17 % (standard deviation) and the final ones by less than 4 %. Below about 3 km the final models part again. The numbers are in `output/5_starts/data/starts.csv`, the misfits in `fits.csv`.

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

## Before interpreting a structure

1. It is wider than the resolution length and wider than about one wavelength.
2. Its change of Vs is larger than two standard deviations.
3. It stays when the smoothing weight or the starting model changes.
4. It appears in the [velocity maps](inversion.md#velocity-maps) of several neighbouring periods.

The methods are explained in [Resolution and errors](../manual/7_resolution.md).
