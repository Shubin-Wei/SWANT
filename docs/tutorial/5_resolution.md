# 5. Test the resolution and interpret the model

[中文](5_resolution.zh.md) | English

Two tests say what the model can show. Run both after the final `swant inv`.

## Checkerboard

Read the horizontal spacing in the `grid: ... every ... km` line in `4_inv/log.txt`. Choose cell sizes at least twice that spacing. For example, with spacing no greater than 0.75 km, test two sizes:

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

Compare the input and recovered patterns in `5_checker_<size>km/figures/checker.png`, and read the correlation and slope per depth in `data/recovery.csv`: near 1, structures of that size come back at that depth. More, including vertical resolution and cells narrower than two wavelengths: [Checkerboard](../howto/checkerboard.md).

## Averaging kernels

The checkerboard shows how one pattern comes back. To see what the value at a node of the final model is an average of, run:

```bash
swant resolution -c my.yaml
```

Read `5_resolution/figures/resolution.png` and the summary per depth in the log: the horizontal resolution, and the depth range that each value averages. Where the centre of the kernel is shallower than the node, the value there mostly repeats the shallower structure. How to read each panel, and the standard deviation of Vs: [Averaging kernels](../howto/averaging_kernels.md).

## Interpret the model

Interpret the actual model using these diagnostics together:

- **Coverage:** paths and DWS identify regions with direct sensitivity.
- **Fit:** inspect residuals and `var_reduction_pct` and `robust_sd_final_s` per period; return to the dispersion checks for poorly fitted periods.
- **Velocity bounds:** if nodes reach the model limits, investigate their associated data and the chosen bounds before interpreting their amplitudes.
- **Averaging:** at each depth read the model as an average over the width and depth range of `swant resolution`.
- **Resolution:** compare multiple checkerboard sizes at each depth. A well-recovered pattern supports resolution of features of that scale under the tested geometry and regularization. Check the observed dispersion for directional-noise, higher-mode and phase-cycle errors.

See also the [limits](../limits.md), and the [comparison with synthetic truth](../accuracy.md).
