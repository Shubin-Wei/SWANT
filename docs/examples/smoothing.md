# Smoothing weight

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

## Result

![L-curve, models with three weights against the truth, checkerboard with rays and waves](../../examples/methods/smoothing/figures/smoothing.png)

*(a) Residual against roughness for six weights. (b) Correlation of the models of three weights with the truth. (c) Share of a 3 km checkerboard recovered at each depth, with rays and with waves. (d–g) True Vs perturbation at 0.4 km, and the models of the three weights.*

- The L-curve (a) has no sharp bend, so SWANT marks no weight. This is common; compare the models instead, as in (e–g).
- A weight of 0.02 leaves speckles (e), and 1 takes away most of the amplitude (g). The default 0.15 is nearest to the truth here. The best weight for other data depends on their errors and on the ground.
- In the checkerboard (c) rays and waves agree down to 1 km. Below, the waves are longer than the cells, and the result with rays is too good.

## See also

- [Choose the smoothing weight](../howto/smoothing_weight.md)
- [Test the resolution with a checkerboard](../howto/checkerboard.md)
- [Methods 6](../methods/6_inversion.md)
- [Methods 7](../methods/7_resolution.md)
- [Background, chapter 6](../basics/6_resolution.md)
