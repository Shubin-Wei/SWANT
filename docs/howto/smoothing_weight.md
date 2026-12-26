# Choose the smoothing weight

[中文](smoothing_weight.zh.md) | English

The weight `inv.weight` decides how strong and how sharp the anomalies of the model are. `swant lcurve` inverts the data with several weights and plots the misfit against the roughness of the model, the L-curve.

![L-curve, models with three weights against the truth, checkerboard with rays and waves](../../examples/methods/smoothing/figures/smoothing.png)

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

## Notes

- Many real curves have no clear bend. Compare the models with several weights, and interpret structures that appear in all of them.
- Make sure that the range is wide enough: it should contain a rough model and an overly smooth one.

## See also

- Example: [Smoothing weight and checkerboard](../examples/smoothing.md)
- Method: [Methods 6](../methods/6_inversion.md#direct-3-d-inversion)
- Options: [Parameters](../parameters.md#swant-lcurve)
