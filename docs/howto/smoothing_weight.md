# Choose the smoothing weight

[中文](smoothing_weight.zh.md) | English

The weight `inv.weight` decides how strong and how sharp the anomalies of the model are. `swant lcurve` inverts the data with several weights and plots the misfit against the roughness of the model, the L-curve.

**Where it belongs:** after a first `swant inv`, before you interpret the model; both waves.

## When to use it

Before you interpret the strength of anomalies, and before the checkerboard and the averaging kernels, which use the same weight. For a first look the default of 0.15 will do.

## Run it

After `swant inv`:

```bash
swant lcurve -c my.yaml
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # your own values, at least three
```

It takes as long as one inversion for each weight, seven by default. Then set `inv.weight` and run `swant inv` again.

## Look at the result

In `5_lcurve/figures/lcurve.png` a larger weight gives a smoother model and a larger misfit.

- A red circle marks the weight at the bend of the curve, when there is a clear one. It is a good first choice.
- Grey points have both more misfit and more roughness than another weight. Do not use them.
- Without a clear bend, choose the largest weight that still fits the data nearly as well as smaller ones, and compare the models on both sides of it.

## Compared with the true model

The example inverts the data of the [quick start](../quickstart.md) with several weights (9 min on 8 cores):

```bash
bash examples/methods/smoothing/run.sh ../swant_quick ../swant_smoothing 8
```

![L-curve, models with three weights against the truth, checkerboard with rays and waves](../../examples/methods/smoothing/figures/smoothing.png)

*(a) Residual against roughness for six weights. (b) Correlation of the models of three weights with the truth. (c) Share of a 3 km checkerboard recovered at each depth, with rays and with waves.*

![The true model and those of three weights](../../examples/methods/smoothing/figures/smoothing_maps.png)

*True Vs perturbation at 0.4 km, and the models of three weights; dashed: the true outlines.*

The L-curve has no sharp bend, so SWANT marks no weight. A weight of 0.02 leaves speckles; 1 takes away most of the amplitude, down to 0.2–0.4 of the true one. The default 0.15 is nearest to the truth here. The best weight for other data depends on their errors and on the ground.

## Notes

- Many real curves have no clear bend. Compare the models with several weights, and interpret structures that appear in all of them.
- Make sure that the range is wide enough: it should contain a rough model and an overly smooth one.

## See also

- [Checkerboard](checkerboard.md)
- Method: [Methods 6](../methods/6_inversion.md#direct-3-d-inversion)
- Options: [Parameters](../parameters.md#swant-lcurve)
