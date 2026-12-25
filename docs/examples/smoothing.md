# Smoothing weight and checkerboard

[中文](smoothing.zh.md) | English

How strong should the smoothing be, and how small a structure can the array see? The example answers both for the quick example, where the truth is known, and shows what the two usual tests, the L-curve and the checkerboard, can and cannot tell.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the measurements of the [quick example](quick.md) | 9 min | 0.6 GB | 0.3 GB |

## Run it

After the quick example:

```bash
bash examples/methods/smoothing/run.sh /path/to/quick /path/to/smoothing 8
```

It runs `swant lcurve` with six weights, `swant inv` with weights 0.02 and 1 beside the default 0.15 of the quick example, and `swant checker --size 3` with the travel times of rays and, with `--waves`, of waves.

## What you should see

![L-curve, models with three weights against the truth, checkerboard with rays and waves](../../examples/methods/smoothing/figures/smoothing.png)

*(a) Residual against roughness for six weights. (b) Correlation of the models of three weights with the truth. (c) Share of a 3 km checkerboard recovered at each depth, with rays and with waves. (d–g) True Vs perturbation at 0.4 km, and the models of the three weights.*

- The L-curve (a) has no sharp bend, so SWANT marks no weight. This is common. Then compare models, as in (e–g).
- The default 0.15 is nearest to the truth at every depth here (r 0.65–0.83, against 0.50–0.67 with 0.02 and 0.49–0.68 with 1). With 0.02 speckles appear (e); with 1 only a quarter to a third of the amplitude is left (g).
- In the checkerboard (c) rays and waves agree down to 1 km and part below: at 2 km the slope is 0.44 with rays and −0.22 with waves. The waves that reach this depth are longer than the cells.

## What not to trust

- A checkerboard as proof of the model. It tests the paths and the smoothing with the starting model, not the measurements, and with rays it is too good for cells narrower than about two wavelengths.
- Structures that appear with one weight only, such as the speckles at 0.02.
- The best weight here as the best for your data: it depends on the errors and the ground.

**See also**: [Choose the smoothing weight](../howto/smoothing_weight.md) · [Test the resolution with a checkerboard](../howto/checkerboard.md) · [methods section 6](../methods/6_inversion.md) · [methods section 7](../methods/7_resolution.md) · [basics, page 6](../basics/6_resolution.md)
