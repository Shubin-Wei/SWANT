# Test the resolution with a checkerboard

[中文](checkerboard.zh.md) | English

`swant checker` puts a pattern of fast and slow cells on the starting model, computes the travel times along your paths, adds noise like that of your data, and inverts them. Where the pattern returns, structures of that size are resolved.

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
| `--joint` | tests the [joint inversion](joint_inversion.md), with the Rayleigh configuration |

## Look at the result

Each run writes a folder `5_checker_…`:

- `figures/checker.png` shows the input and the recovered pattern at each depth.
- `data/recovery.csv` gives the correlation, for position and sign, and the slope, for the amplitude: below 1 the anomalies come out too weak.
- For a line the pattern is shifted to four positions; the table gives their mean and range.
- With `--joint`, `recovery.png` also shows how much of an anomaly in Vsv is taken for Vsh/Vsv, and the reverse.

## Notes

- The test shows what paths and smoothing allow. It takes the measurements as correct, so check the dispersion curves separately.
- With rays, cells of about a wavelength or smaller look better recovered than real bodies of that size would be. Use `--waves` for them.
- A pattern that is the same at all depths can return at depth through the vertical smoothing alone. Use `--flip-depth` before you interpret the deepest nodes.

## See also

- Background: [Resolution](../basics/6_resolution.md)
- Example: [Smoothing weight and checkerboard](../examples/smoothing.md)
- Method: [Methods 7](../methods/7_resolution.md)
- Options: [Parameters](../parameters.md#swant-checker)
