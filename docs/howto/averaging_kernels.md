# See what each model value averages

[中文](averaging_kernels.zh.md) | English

Every value of a tomographic model is an average over some width and depth range. `swant resolution` computes this range, the averaging kernel, for the nodes of your model. With `--errors` it also gives the standard deviation of Vs.

**Where it belongs:** after the final `swant inv`; both waves.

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

- **Upper two rows.** The kernel of the node nearest to the centre of the array (cross) at up to three depths, on a map and in a section. When it lies beside or above the cross, so does the ground the value comes from.
- **Lower left.** Each row is one depth of the model and shows how much of its value comes from each true depth. The black frame marks the depth itself; contributions within ±5 % have no number.
- **Lower right.** The horizontal resolution at each depth, and the distance from the node to the centre of the kernel.

Structures narrower than the horizontal resolution, or thinner than the depth range, are smeared out. `data/resolution.csv` gives the numbers for every node.

### Errors of Vs

`--errors` draws a second figure, `5_resolution/figures/errors.png`: Vs, and below it the standard deviation of Vs in percent at the same places. An areal array gets maps at up to four depths, a line the section along it.

![Vs and its error at four depths](../figures/tutorial/errors.png)

*The quick example. Above: Vs. Below: its error, with the same colours at every depth.*

- An anomaly is significant when it is clearly larger than the error at its place, for example twice as large.
- The dots are the nodes where the error was calculated, at most `--nodes` over all depths (default 500). Between them it is interpolated. Outside them the map is blank: the error there is not known. More `--nodes` give a more detailed map.
- The error refers to the true Vs averaged with the kernel. A small error does not mean that a small structure is resolved, so read this figure together with `resolution.png`.
- Errors shared by all pairs are not included: noise from one side, a wrong reference curve, attenuation. Next to sharp steps of velocity near the surface the error can be underestimated.

`resolution.csv` also gives the parts the error is made of ([Methods 7](../methods/7_resolution.md#errors-of-vs-swant-resolution---errors)).

### Compare with a borehole

Average the log over the depth range of the kernel (`resolution.csv` gives its centre and thickness), and average the slowness 1/Vs instead of Vs: long waves see thin layers as one softer medium (Backus 1962).

## Compared with the true model

On the results of the [quick start](../quickstart.md) (20 s on 8 cores):

```bash
bash examples/methods/resolution/run.sh ../swant_quick 8
```

![Averaging kernels and the averaged true model](../../examples/methods/resolution/figures/resolution.png)

*(a, b) Averaging kernel of the node at the cross, 0.4 km deep, on a map (summed over depth) and in a section. (d, e) The same for the node at 1 km. Dashed: outlines of the structures. (c) Vs at the cross. (f) Thickness and width of the kernels, medians of all nodes.*

| Vs (km/s) at the cross | Truth | Truth averaged with the kernel | SWANT |
|---|---|---|---|
| 0.4 km | 1.85 | 1.81 | 1.79 |
| 1.0 km | 2.80 | 2.46 | 2.39 |
| 2.0 km | 3.15 | 3.13 | 3.29 |

*SWANT 4.0.0.*

The value at 0.4 km averages over about 0.5 km of depth, and the one at 1 km over 2.2 km. The model therefore cannot tell where a structure at 1 km begins or ends. At 0.4 and 1 km the model agrees with the averaged truth within 3 %; compared with the truth itself the value at 1 km would seem 0.4 km/s too slow. At 2 km, near the bottom of the model, it is 5 % too fast.

## Notes

- The kernels contain the paths, the weights, the smoothing and the damping. They take the measurements as correct.
- With the default `inv.travel_times: rays` they do not contain the width of the waves. Do not interpret details below half a wavelength.
- The memory grows with the number of travel times squared.
- It is not available for `swant joint` or with `inv.damping: 0`.

## See also

- Background: [Resolution](../basics/6_resolution.md)
- [Checkerboard](checkerboard.md)
- Method: [Methods 7](../methods/7_resolution.md#averaging-kernels-swant-resolution)
