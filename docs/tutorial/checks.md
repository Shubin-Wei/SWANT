# 6. Check the model

[中文](checks.zh.md) | English

Before a structure is interpreted, two questions need an answer: is it large enough to be seen by this array, and is it larger than the error of Vs there?

## Checkerboard

`swant checker` replaces the ground by a known pattern of fast and slow cells, computes the travel times along the same paths, adds noise and inverts them.

```bash
swant checker -c yellowstone.yaml --size 150
```

![Input pattern and recovered checkerboard at several depths](../figures/tutorial/checker.svg)

*First map: input pattern with cells of 150 km. The others: the pattern recovered at several depths.*

Where the pattern comes back, structures of this size can be interpreted. Here 84 % of the amplitude comes back at the surface and 35 % at 75 km. Where it is weaker than the input, real structures come out weaker too. Run the test with the size of the structures of interest: the answer holds for that size only.

## Resolution length and errors

`swant resolution` computes over which volume each value of the model is an average, and with `--errors` the standard deviation of Vs.

```bash
swant resolution -c yellowstone.yaml --errors
```

![Resolution length at six depths](../figures/tutorial/resolution_length.svg)

![Resolution length along two sections](../figures/tutorial/resolution_length_sections.svg)

*Horizontal resolution length: the width of the area each value is an average of. Red: short; blue: long.*

![Standard deviation of Vs at six depths](../figures/tutorial/errors.svg)

![Standard deviation of Vs along two sections](../figures/tutorial/errors_sections.svg)

*Standard deviation of Vs, from errors of the measured travel times.*

An anomaly is significant when it is wider than the resolution length and clearly larger than the standard deviation at its place, for example twice as large. In this model the standard deviation is about 1 % down to 40 km and exceeds 3 % in places at 75 km, where only the longest periods still sense the ground.

![Averaging kernels at several depths](../figures/tutorial/averaging_kernels.svg)

*Averaging kernels of one place, one row for each depth: on a map (left) and in a section (right). They show where the value at the cross comes from.*

A kernel that reaches far up or down means that the depth of a structure there is poorly known.

More tests are in the gallery: [smoothing weight](../gallery/smoothing_weight.md) and [starting models](../gallery/starting_models.md). Method: [Manual](../manual/7_resolution.md).
