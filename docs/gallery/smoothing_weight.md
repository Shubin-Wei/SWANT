# Smoothing weight

[中文](smoothing_weight.zh.md) | English

`inv.weight` decides how smooth the model is. `swant lcurve` inverts the data with several weights and plots the misfit against the roughness of the model, the L-curve.

![Misfit against roughness of the model for several weights](../figures/gallery/smoothing_weight.svg)

*Misfit of the travel times against the roughness of the model; the numbers are the weights, red the one in use. A larger weight gives a smoother model and a larger misfit.*

## Commands

```bash
swant lcurve -c my.yaml                                 # after swant inv
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # your own values, at least three
```

It takes as long as one inversion for each weight, seven by default. Then set the weight and invert again:

```yaml
inv:
  weight: 0.15
```

```bash
swant inv -c my.yaml
```

The example compares the models of several weights with the true one (9 min with 8 cores):

```bash
bash examples/methods/smoothing/run.sh ../swant_quick ../swant_smoothing 8
```

## Notes

- `log.txt` names the weight at the corner of the curve when there is a clear one. It is a good first choice.
- Without a corner, take the largest weight that still fits the data nearly as well as smaller ones.
- Structures that appear with all weights near the chosen one can be interpreted.
- Choose the weight before the [checkerboard](checkerboard.md) and the [averaging kernels](averaging_kernels.md), which use it.

[Manual](../manual/6_inversion.md) · [Options](../commands.md#swant-lcurve)
