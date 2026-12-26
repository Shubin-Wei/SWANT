# See what each model value averages

[中文](averaging_kernels.zh.md) | English

Every value of a tomographic model is an average over some width and depth range. `swant resolution` computes this range, the averaging kernel, for the nodes of your model. With `--errors` it also gives the standard deviation of Vs.

![Averaging kernels at three depths and their summary](../figures/tutorial/resolution.png)

## When to use it

- Before you state how wide, deep or strong a structure is.
- Before you compare the model with a borehole.

The [checkerboard](checkerboard.md) shows how one pattern is recovered; the kernels show what each node averages.

## Run it

After the final `swant inv`:

```bash
swant resolution -c my.yaml
swant resolution -c my.yaml --errors      # also the standard deviation of Vs
```

## Look at the result

In `5_resolution/figures/resolution.png`:

- **(a–f)** The kernel of the node nearest to the centre of the array (cross) at three depths, on a map and in a section. When it lies beside or above the cross, so does the ground the value comes from.
- **(g)** Each row is one depth of the model and shows how much of its value comes from each true depth. The black frame marks the depth itself.
- **(h)** The horizontal resolution at each depth, and the distance from the node to the centre of the kernel.

Structures narrower than the horizontal resolution, or thinner than the depth range, are smeared out. `data/resolution.csv` gives the numbers for every node.

### Compare with a borehole

Average the log over the depth range of the kernel (`resolution.csv` gives its centre and thickness), and average the slowness 1/Vs instead of Vs: long waves see thin layers as one softer medium (Backus 1962).

## Notes

- The kernels contain the paths, the weights, the smoothing and the damping. They take the measurements as correct.
- With the default `inv.travel_times: rays` they do not contain the width of the waves. Do not interpret details below half a wavelength.
- `--errors` does not contain errors shared by all pairs, such as a wrong reference curve.
- The memory grows with the number of travel times squared.
- It is not available for `swant joint` or with `inv.damping: 0`.

## See also

- Background: [Resolution](../basics/6_resolution.md)
- Example: [Averaging kernels](../examples/resolution.md)
- Method: [Methods 7](../methods/7_resolution.md#averaging-kernels-swant-resolution)
