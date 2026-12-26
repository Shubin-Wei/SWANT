# 5. Test the resolution

[中文](5_resolution.zh.md) | English

Two tests tell which structures the array can show: the checkerboard for a given size, and the averaging kernels for each point of the model.

## Checkerboard

```bash
swant checker -c my.yaml --size 3
```

The model is replaced by a pattern of fast and slow cells 3 km wide, and its travel times along your paths are inverted as the data were. `5_checker_3km/figures/checker.png` shows what comes back.

![Input pattern and recovered checkerboard at eight depths](../figures/tutorial/checker.png)

At depths where the pattern returns, structures of this size are resolved. Here it returns down to about 1.5 km and fades at 2 km. Try two or three sizes, each at least twice the grid spacing (the line `grid:` in `4_inv/log.txt`). `data/recovery.csv` gives the correlation and the share of the amplitude recovered at each depth. More: [checkerboard](../howto/checkerboard.md).

## Averaging kernels

```bash
swant resolution -c my.yaml
```

Every value of the model is an average over some volume. `5_resolution/figures/resolution.png` shows this volume for three depths, on a map (a–c) and in a section (d–f).

![Averaging kernels at three depths and their summary](../figures/tutorial/resolution.png)

Panel (g) shows from which depths each model value comes, and (h) the horizontal resolution at each depth. In this model a value at 0.4 km averages over about 0.5 km of depth, and one at 1 km over more than 2 km. More: [averaging kernels](../howto/averaging_kernels.md).

## Interpret the model

- Interpret structures that are larger than the resolution at their depth and lie where paths cross.
- Smoothing spreads anomalies, so their amplitudes are usually lower than those of the ground.
- Compare models with different `inv.weight`: structures that stay are supported by the data.
- The tests take the measurements as correct. Check the [dispersion curves](3_dispersion.md) first.

The tests are described in [Methods 7](../methods/7_resolution.md).
