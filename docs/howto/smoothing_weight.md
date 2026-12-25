# Choose the smoothing weight

[中文](smoothing_weight.zh.md) | English

## What it does

The smoothing weight `inv.weight` decides how strong and how sharp the anomalies come out. The L-curve shows what each weight costs in fit.

## When to use it

- Before you interpret the strength of anomalies, and before the checkerboard and the averaging kernels, which use the same weight.
- Not needed to see whether the inversion works: the default 0.15 is a fair start for a first run.

## How to run it

After `swant inv`:

```bash
swant lcurve -c my.yaml
```

It inverts once for each of seven weights and reports each `weight` in the log. Other weights: `--weights 0.05 0.1 0.2 0.4` (at least three). Then set `inv.weight` in the configuration and run `swant inv -c my.yaml` again.

## What to look at

`output/5_lcurve/figures/lcurve.png` and `data/lcurve.csv`: a larger weight gives a smoother model and a worse fit.

- A red circle, if present, marks a candidate: the weight at the bend of the curve. A curve without a sharp bend has none and recommends no weight.
- Grey points are worse in both residual and roughness than another weight. Leave them out.
- If no corner is found, look first whether the range of weights was wide enough to show both a rough and an oversmoothed model.
- Without a corner, compare the models of a few weights and interpret the structures that all of them show.

## Limits

- Of 24 curves from synthetic and measured data, 4 have a bend sharp enough to be marked. Expect to decide by comparing models.
- The weight that is right for the L-curve is not proved right for the ground: on the synthetic areal example the sharpest, but blunt bend is at 1.0, on the line the corner is at 0.2 ([accuracy with these weights](../accuracy.md)).
- It takes about as long as the number of weights times one inversion.

## See also

- Example: [Smoothing weight and checkerboard](../examples/smoothing.md)
- How the corner is found: [methods section 6](../methods/6_inversion.md#direct-3-d-inversion)
- Settings: `inv.weight` in [Parameters](../parameters.md#inv-step-4), options in [swant lcurve](../parameters.md#swant-lcurve)
- What a weight costs in resolution: [Averaging kernels](averaging_kernels.md)
