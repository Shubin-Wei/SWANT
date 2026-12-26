# Test the resolution with a checkerboard

[中文](checkerboard.zh.md) | English

`swant checker` puts a pattern of fast and slow cells on the starting model, computes the travel times along your paths, adds noise like that of your data, and inverts them. Where the pattern returns, structures of that size are resolved.

**Where it belongs:** after the final `swant inv` or `swant joint`; both waves.

![Input pattern and recovered checkerboard at eight depths](../figures/tutorial/checker.png)

## When to use it

After the final `swant inv`. Choose cells of the size of the structures you want to interpret; the result holds for that size only.

## Run it

Cells should be at least twice the horizontal grid spacing, which `4_inv/log.txt` gives in the line `grid:`. Try two sizes:

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

| Option | Use |
|---|---|
| `--flip-depth 0.5` | reverses the pattern at this depth, to test the vertical resolution |
| `--waves` | computes waves instead of rays; use it for cells smaller than about two wavelengths |
| `--joint` | tests the [joint inversion](../tutorial/joint.md), with the Rayleigh configuration |

## Look at the result

Each run writes a folder `5_checker_…`:

- `figures/checker.png` shows the input and the recovered pattern at each depth.
- `data/recovery.csv` gives the correlation, for position and sign, and the slope, for the amplitude: below 1 the anomalies come out too weak.
- For a line the pattern is shifted to four positions; the table gives their mean and range.
- With `--joint`, `recovery.png` also shows how much of an anomaly in Vsv is taken for Vsh/Vsv, and the reverse.

In the figure of the [smoothing weight](smoothing_weight.md#compared-with-the-true-model), panel (c), a 3 km checkerboard returns nearly alike with rays and with waves down to 1 km (0.69 and 0.75 of the amplitude). At 1.5 km, where the waves are longer than the cells, the test with rays still returns 0.62 and that with waves only 0.37: the one with rays is too good.

## Notes

- The test shows what paths and smoothing allow. It takes the measurements as correct, so check the dispersion curves separately.
- With rays, cells of about a wavelength or smaller look better recovered than real bodies of that size would be. Use `--waves` for them.
- A pattern that is the same at all depths can return at depth through the vertical smoothing alone. Use `--flip-depth` before you interpret the deepest nodes.

## See also

- Background: [Resolution](../basics/6_resolution.md)
- [Smoothing weight](smoothing_weight.md)
- Method: [Methods 7](../methods/7_resolution.md)
- Options: [Parameters](../parameters.md#swant-checker)
