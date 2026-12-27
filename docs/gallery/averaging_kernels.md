# Averaging kernels and errors

[中文](averaging_kernels.zh.md) | English

Every value of a model is an average over some width and depth. `swant resolution` computes this averaging kernel for the nodes of the model, and with `--errors` the standard deviation of Vs.

![Averaging kernels at three depths](../figures/gallery/averaging_kernels.svg)

*Averaging kernels of one place, one row for each depth: on a map (left) and in a section (right). The value at the cross is an average over the coloured volume; the blue line shows the horizontal resolution and the thickness in `resolution.csv`, which also counts weak parts far from the centre.*

## Commands

```bash
swant resolution -c my.yaml                 # after swant inv
swant resolution -c my.yaml --errors        # also the standard deviation of Vs
```

`5_resolution/data/resolution.csv` gives for each node the horizontal resolution, the centre and the thickness of the kernel and, with `--errors`, the standard deviation. Maps and sections of the resolution length and of the standard deviation are in the [tutorial](../tutorial/checks.md#resolution-length-and-errors).

The example compares the model with the true one averaged by the kernels (20 s with 8 cores):

```bash
bash examples/methods/resolution/run.sh ../swant_quick 8
```

## Notes

- Before comparing the model with a borehole, average the log over the depths of the kernel. Average 1/(ρVs²), not Vs: for waves much longer than the layers, a stack of thin layers acts as one softer medium (Backus 1962).
- In the example the value at 0.4 km averages over about 0.5 km of depth, and that at 1 km over 2.2 km.
- The errors come from the scatter of the travel times and from the assumptions on Vp, on Vs between the nodes and on Vs below the model. Errors shared by all pairs, such as a wrong reference curve or uneven noise, are not included.
- Where the horizontal distance from the node to the centre of its kernel (`centre_offset_km`) is as large as the resolution length, the value comes from beside the node: this happens at the edge of an array and near the ends of a line.
- With rays the kernels do not contain the width of the waves: details narrower than about one wavelength are not resolved.
- The memory grows with the square of the number of travel times: 3.8 GB for 21 800. `swant joint` and `inv.damping: 0` are not covered.

[Manual](../manual/7_resolution.md) · [Options](../commands.md#swant-resolution)
