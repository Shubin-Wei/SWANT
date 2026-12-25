# Averaging kernels: what a value of the model stands for

[中文](resolution.zh.md) | English

No value of a tomographic model belongs to a point: it is an average over a volume. `swant resolution` computes that volume, the averaging kernel, for the nodes of the model.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the results of the [quick example](quick.md) | 20 s | 0.6 GB | 3 MB |

## Run it

After the quick example, on its work folder:

```bash
bash examples/methods/resolution/run.sh /path/to/quick 8
```

## What you should see

![Averaging kernels and the averaged true model](../../examples/methods/resolution/figures/resolution.png)

*(a, b) Averaging kernel of the node at the cross, 0.4 km deep, on a map (summed over depth) and in a section; the colour is the weight relative to the largest. (d, e) The same for the node at 1 km. Grey lines: outlines of the structures. (c) Vs at the cross. (f) Thickness and width of the kernels, medians of all nodes.*

SWANT's own figures and the table of all nodes are in `output/5_resolution/`.

The value at 0.4 km is an average over about 0.5 km of depth; the one at 1 km over more than 2 km, so the model cannot tell where a structure at that depth begins or ends. Panel (c) is the check: the true model averaged with the kernels agrees with SWANT to 0.07 km/s at every depth but the last, although both differ from the true layers.

## What not to trust

Do not interpret single layers below about 0.8 km here, nor the last node (2 km), which also takes up what lies below it.

**See also**: [Averaging kernels](../howto/averaging_kernels.md) · [methods section 7](../methods/7_resolution.md) · [smoothing weight and checkerboard](smoothing.md)
