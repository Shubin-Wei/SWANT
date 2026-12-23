# Choosing the smoothing weight (optional)

[中文](smoothing_weight.zh.md) | English

The smoothing weight `inv.weight` decides how strong and how sharp the anomalies come out. The L-curve shows what each weight costs in fit.

If the model needs a smoothing-weight assessment, run:

```bash
swant lcurve -c my.yaml
```

This runs inversions at seven weights by default, reporting each `weight` in the log. Inspect `output/5_lcurve/figures/lcurve.png` and `data/lcurve.csv`: increasing weight produces smoother models at the expense of fit. A red circle, if present, identifies a candidate trade-off weight; a curve without a sharp bend has none and recommends no weight. Grey points are worse in both residual and roughness than another weight. If no corner is found, review the trial range (see [parameters](../parameters.md#swant-lcurve)). Set `inv.weight`, rerun `swant inv -c my.yaml`, and proceed to resolution tests.
