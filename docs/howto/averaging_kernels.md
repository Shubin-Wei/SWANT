# See what each value of the model is an average of

[中文](averaging_kernels.zh.md) | English

## What it does

Every value of a tomographic model is an average over some width and depth. `swant resolution` computes this range, the averaging kernel, for the nodes of your final model. With `--errors` it also gives the standard deviation of Vs.

## When to use it

- After the final `swant inv`, before you say how wide, how deep or how strong a structure is, and before you compare the model with a borehole.
- It complements the [checkerboard](checkerboard.md): the checkerboard shows how one pattern comes back, the kernels what each node averages.
- Not available for `swant joint`, and not with `inv.damping: 0`.

## How to run it

```bash
swant resolution -c my.yaml
```

```bash
swant resolution -c my.yaml --errors
```

## What to look at

`data/resolution.csv` in `output/5_resolution` gives, at nodes under the array, the horizontal resolution (km), the horizontal distance from the node to the centre of the averaging kernel (km), the centre and thickness (km) of the depth range averaged and the sum of the averaging kernel; the log summarizes them per depth. In `figures/resolution.png`, (a–f) show the averaging kernels of three depths at the node nearest the array centre (cross; dot in the maps: the centre of the kernel), as maps summed over depth and as sections along the array: a kernel that lies beside or above the cross means that the value there comes from beside or above. Read (g) along a row: how much each true depth layer contributes to the model value at that depth (`data/depth_kernels.csv`; the framed cell is the depth itself; negative: the layer enters with the opposite sign). (h) is the horizontal resolution and the distance from the kernel centre to the node: where the distance is not small against the resolution, the value belongs beside the node. A structure narrower than the horizontal resolution or thinner than the depth range is smeared. Where the centre is shallower than the node, the value there mostly repeats the shallower structure. It takes minutes, growing with the number of travel times and nodes. `swant resolution -c my.yaml --errors` adds the standard deviation of Vs ([methods section 7](../methods/7_resolution.md#errors-of-vs-swant-resolution---errors)).

### Comparing with a borehole or a layered model

A long wave sees thin layers as one uniform medium whose shear stiffness is the mean of the reciprocals (Backus 1962), which lies below the arithmetic mean of Vs. Compared with the plain mean, a correct inverted model therefore looks too slow wherever Vs changes in steps. Average the *slowness* 1/Vs of the log over the depth range of the averaging kernel (its centre and thickness in `resolution.csv`), then take the reciprocal. On 40 columns of the areal example, with exact velocities, the median difference of the inverted Vs fell from 0.92 to 0.43 % and its mean from −0.6 to −0.2 %; on the noise-free areal array from 1.2 to 0.7 % (mean −1.5 to −1.1 %). On synthetic arrays with smoother structure it made no difference. The rest comes from the straight lines between nodes, the fixed half-space and the linearization, and is in the parts `steps`, `half_space` and `linear` above.

## Limits

- The kernels contain the paths, the noise weights, the smoothing and the damping. They do not contain errors of the measurements such as wrong cycle counts, higher modes or directional noise.
- With the default `inv.travel_times: rays` they do not contain that a wave averages over about a wavelength around the ray. Read details smaller than half a wavelength with caution.
- `--errors` covered the averaged truth within two standard deviations at 92–94 % of the nodes of the two examples (95 % is right), and at 85 % for blocks with sharp sides. At the deepest nodes it is mostly too large; errors that all pairs have in common are not in it ([table and parts](../methods/7_resolution.md#errors-of-vs-swant-resolution---errors)).
- Memory grows with the square of the number of travel times ([swant resolution](../parameters.md#swant-resolution)).

## See also

- What sets the resolution: [basics, page 6](../basics/6_resolution.md)
- Example: [Averaging kernels](../examples/resolution.md)
- Principle: [methods section 7](../methods/7_resolution.md#averaging-kernels-swant-resolution)
- Files: [Output files](../files.md#output-files)
