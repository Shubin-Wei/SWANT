# 5. Test the resolution and interpret the model

[中文](5_resolution.zh.md) | English

## Checkerboard

Read the horizontal spacing in the `grid: ... every ... km` line in `4_inv/log.txt`. Choose cell sizes at least twice that spacing. For example, with spacing no greater than 0.75 km, test two sizes:

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

To test vertical resolution, keep one size and reverse the perturbation sign at a depth within the inverted interval, e.g. `swant checker -c my.yaml --size 3 --flip-depth 0.5`. For cells narrower than about two wavelengths add `--waves`: rays alone make them look too good ([methods, section 7](../methods/7_resolution.md)). The tests use the starting model with alternating perturbations (default ±10%), the inversion's paths and settings and noise estimated from its residuals. Check the log for the size, noise and progress; line arrays report each `phase n/4` with iteration detail for the first phase.

Inspect the `5_checker_*` folders in `output` (depth-reversed tests have a `_flip<depth>km` suffix). Compare input and recovered patterns at the plotted depths in `figures/checker.png` and the statistics for all inverted depths in `data/recovery.csv`. Higher correlation indicates better recovery of the pattern's position and sign; slope measures overall amplitude recovery (below one indicates attenuation, above one overshoot). For lines, the table averages four along-line phases at nodes near stations, while the figure shows the unshifted pattern. Inspect the ranges in the log.

## Averaging kernels

The checkerboard shows how one pattern comes back. To see what the value at a node of the final model is an average of, run:

```bash
swant resolution -c my.yaml
```

`data/resolution.csv` in `output/5_resolution` gives, at nodes under the array, the horizontal resolution (km), the horizontal distance from the node to the centre of the averaging kernel (km), the centre and thickness (km) of the depth range averaged and the sum of the averaging kernel; the log summarizes them per depth. In `figures/resolution.png`, (a–f) show the averaging kernels of three depths at the node nearest the array centre (cross; dot in the maps: the centre of the kernel), as maps summed over depth and as sections along the array: a kernel that lies beside or above the cross means that the value there comes from beside or above. Read (g) along a row: how much each true depth layer contributes to the model value at that depth (`data/depth_kernels.csv`; the framed cell is the depth itself; negative: the layer enters with the opposite sign). (h) is the horizontal resolution and the distance from the kernel centre to the node: where the distance is not small against the resolution, the value belongs beside the node. A structure narrower than the horizontal resolution or thinner than the depth range is smeared. Where the centre is shallower than the node, the value there mostly repeats the shallower structure. It takes minutes, growing with the number of travel times and nodes. `swant resolution -c my.yaml --errors` adds the standard deviation of Vs ([methods section 7](../methods/7_resolution.md#errors-of-vs-swant-resolution---errors)).

## Interpret the model

Interpret the actual model using these diagnostics together:

- **Coverage:** paths and DWS identify regions with direct sensitivity.
- **Fit:** inspect residuals and `var_reduction_pct` and `robust_sd_final_s` per period; return to the dispersion checks for poorly fitted periods.
- **Velocity bounds:** if nodes reach the model limits, investigate their associated data and the chosen bounds before interpreting their amplitudes.
- **Averaging:** at each depth read the model as an average over the width and depth range of `swant resolution`.
- **Resolution:** compare multiple checkerboard sizes at each depth. A well-recovered pattern supports resolution of features of that scale under the tested geometry and regularization. Check the observed dispersion for directional-noise, higher-mode and phase-cycle errors.

See [methods, sections 7–9](../methods/7_resolution.md) for the recovery statistics, limits and comparisons against synthetic truth.
