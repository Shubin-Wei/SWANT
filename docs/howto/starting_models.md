# Test how much the starting model matters

[中文](starting_models.zh.md) | English

The inversion improves a starting model until the travel times fit. Where the data say little, the result stays near the start. `swant starts` inverts the same data from three other starting models and shows at which depths the results come together.

**Where it belongs:** after `swant inv`; both waves.

## When to use it

Before you interpret the velocities themselves, above all in the deepest layers. Choose the smoothing weight first.

## Run it

After `swant inv`:

```bash
swant starts -c my.yaml
swant starts -c my.yaml --change 20      # 20 % faster and slower instead of 10 %
```

It takes about as long as three inversions. The starting models are that of `swant inv`, the same 10 % faster, the same 10 % slower, and a straight line from its surface to its half-space. Data, grid, smoothing and velocity limits stay the same.

## Look at the result

![Starting models, final models and their spread](../figures/tutorial/starts.png)

*The [quick example](../quickstart.md).*

`5_starts/figures/starts.png` has three parts:

- (a) the four starting models;
- (b) the mean velocity of each final model at every depth, on the same scale. Where the lines lie together, the data decide; where they stay apart, the starting model still does;
- (c) the standard deviation among the four, before and after the inversion.

The numbers are in `5_starts/data/starts.csv`, and how well each final model fits in `fits.csv`. A model that fits clearly worse than the others did not get as far; compare the others.

## Notes

- The deepest velocity, the half-space, is not inverted. Each model keeps its own, and the layers just above make up for it: a half-space that is too slow makes them faster. Expect the lines to part near the bottom.
- Lines that lie together do not prove the velocity right. An error of the measured velocities, or a layer thinner than the spacing of the depth nodes, is the same in all four.
- The values are for a whole depth. They do not say which part of a map is better.
- For Love waves the slower model keeps the half-space of `swant inv`, because Love waves exist only above a faster half-space.

## See also

- [See what each model value averages](averaging_kernels.md) and [Test the resolution with a checkerboard](checkerboard.md)
- Options: [Parameters](../parameters.md#swant-starts)
- Papers with this test: Fang et al. (2015), Xie et al. (2021); recommended by Foti et al. (2018) ([references](../references.md))
