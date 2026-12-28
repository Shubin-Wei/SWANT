# 6. Check the model

[中文](checks.zh.md) | English

Before a structure is interpreted, two questions need an answer: is it large enough to be seen by this array, and is it larger than the error of Vs there?

## Checkerboard

`swant checker` replaces the ground by a known pattern of fast and slow cells, computes the travel times along the same paths, adds noise and inverts them.

```bash
swant checker -c yellowstone.yaml --size 150
```

![Input pattern and recovered checkerboard at several depths](../figures/tutorial/checker.svg)

*First map: input pattern with cells of 150 km. The others: the pattern recovered at several depths; the percentage is the share of the amplitude that comes back.*

Where the pattern comes back, the paths are dense enough for structures of this size. Here 84 % of the amplitude comes back at the surface and 35 % at 75 km. Where it is weaker than the input, real structures come out weaker too. Run the test with the size of the structures of interest: the answer holds for that size only.

The test uses rays, so a second limit remains: structures narrower than about one wavelength come out too weak, whatever the test shows. The wavelength is about 20 km at 6.7 s and 190 km at 50 s.

## Resolution length and errors

`swant resolution` computes over which volume each value of the model is an average, and with `--errors` the standard deviation of Vs.

```bash
swant resolution -c yellowstone.yaml --errors
```

![Resolution length at six depths](../figures/tutorial/resolution_length.svg)

![Resolution length along two sections](../figures/tutorial/resolution_length_sections.svg)

*Horizontal resolution length: two standard deviations of the Gaussian that fits the averaging kernel. Red: short; blue: long.*

![Standard deviation of Vs at six depths](../figures/tutorial/errors.svg)

![Standard deviation of Vs along two sections](../figures/tutorial/errors_sections.svg)

*Standard deviation of Vs. It combines the scatter of the travel times with what the inversion has to assume: Vp, the change of Vs between the nodes, and Vs below the deepest node.*

The resolution length is not the width that comes back in full. A single structure as wide as the resolution length keeps about half of its amplitude, one twice as wide most of it. Cells of a checkerboard of this width keep less than a tenth, because fast and slow neighbours cancel, and cells twice as wide about half.

An anomaly is significant when it is wider than the resolution length and than about one wavelength of the waves that reach its depth, and clearly larger than the standard deviation at its place, for example twice as large. In this model the standard deviation is about 1 % down to 40 km. At 75 km its median is 2.7 % and it exceeds 3 % in places, mainly because Vs below the deepest node is not known.

The table lists, for each depth node of this run, the inversion period with the largest sensitivity per kilometre of depth (`start_model.csv` and `start_fit.csv`), its wavelength, and the median horizontal resolution length (`resolution.csv`):

| Depth (km) | Main period (s) | Wavelength (km) | Resolution length (km) |
|---|---|---|---|
| 0 | 6.7 | 20 | 45 |
| 5 | 6.7 | 20 | 46 |
| 10 | 6.7 | 20 | 46 |
| 15 | 10.0 | 31 | 47 |
| 20 | 13.3 | 43 | 49 |
| 30 | 20.0 | 68 | 52 |
| 40 | 25.0 | 88 | 57 |
| 50 | 33.3 | 123 | 61 |
| 75 | 50.0 | 191 | 70 |

Above 20 km the resolution length (path spacing and smoothing) is the wider limit; below 30 km the wavelength is wider.

![Averaging kernels at several depths](../figures/tutorial/averaging_kernels.svg)

*Averaging kernels of one place, one row for each depth: on a map (left) and in a section (right). They show where the value at the cross comes from.*

A kernel that reaches far up or down means that the depth of a structure there is poorly known.

More tests are in the gallery: [smoothing weight](../gallery/smoothing_weight.md) and [starting models](../gallery/starting_models.md). Method: [Manual](../manual/7_resolution.md).
