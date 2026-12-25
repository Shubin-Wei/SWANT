# Test the resolution with a checkerboard

[中文](checkerboard.zh.md) | English

## What it does

`swant checker` puts a pattern of fast and slow cells into the starting model, computes its travel times for your paths with noise like yours, inverts them, and compares what comes back with what was put in.

## When to use it

- After the final `swant inv`, for every size of structure you want to interpret: a checkerboard only speaks for its own cell size.
- Not as a test of the measurements. Its data are computed without their errors, so it can look good while the model is wrong.

## How to run it

Read the horizontal spacing in the `grid: ... every ... km` line in `4_inv/log.txt`. Choose cell sizes at least twice that spacing. For example, with spacing no greater than 0.75 km, test two sizes:

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

To test vertical resolution, keep one size and reverse the perturbation sign at a depth within the inverted interval, e.g. `swant checker -c my.yaml --size 3 --flip-depth 0.5`. For cells narrower than about two wavelengths add `--waves`: rays alone make them look too good ([methods, section 7](../methods/7_resolution.md)). The tests use the starting model with alternating perturbations (default ±10%), the inversion's paths and settings and noise estimated from its residuals. Check the log for the size, noise and progress; line arrays report each `phase n/4` with iteration detail for the first phase.

For the joint inversion of Rayleigh and Love waves add `--joint`, with the configuration of the Rayleigh waves:

```bash
swant checker -c my.yaml --size 2 --joint
```

## What to look at

Inspect the `5_checker_*` folders in `output` (depth-reversed tests have a `_flip<depth>km` suffix). Compare input and recovered patterns at the plotted depths in `figures/checker.png` and the statistics for all inverted depths in `data/recovery.csv`. Higher correlation indicates better recovery of the pattern's position and sign; slope measures overall amplitude recovery (below one indicates attenuation, above one overshoot). For lines, the table averages four along-line phases at nodes near stations, while the figure shows the unshifted pattern. Inspect the ranges in the log.

With `--joint`, `recovery.png` also shows how much of an anomaly in Vsv comes back as Vsh/Vsv, and the reverse. How each number is defined: [methods section 7](../methods/7_resolution.md#checkerboard-swant-checker).

## Limits

Because the test uses the inversion’s forward calculation and paths, its recovery describes the effects of path coverage and regularization. Cycle-count errors and higher modes in the measurements can degrade the actual model independently of checkerboard recovery.

With the default `inv.travel_times: rays` the test uses rays twice, for its data and for their inversion, and cells about a wavelength wide or smaller seem better recovered than such bodies in the ground, which delay a real wave less ([Image bodies about as small as the wavelength](wave_travel_times.md#when-to-use-it)). `--waves` computes the phase travel times of the checkerboard as those of waves ([section 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)) and inverts them as the data are inverted; use it for cells narrower than about two wavelengths. On the quick example with 3 km cells the two agree down to 1 km (slopes 0.63–0.75), but at 2 km, seen only by wavelengths of about 5 km, the correlation is 0.78 with rays and −0.21 with waves: there the cells are not resolved. It needs level ground (no `data.topography`), and `--joint` does not have it.

With `--joint`:

A checkerboard that keeps its sign with depth can come back at depth through the vertical smoothing alone. With `--flip-depth` (Hu, Yao & Huang 2020 reverse theirs at 15 km) the deep nodes have to be resolved by themselves; compare both before interpreting γ of the deepest nodes.

For orientation, two synthetic near-surface arrays (cells 1 km, ±10 %, the default weights; an areal one inverted to 0.2 km, a line to 0.5 km) gave: γ 0.9–1.0 down to 0.06 km but only 0.3 (areal) and 0.13 (line) at the deepest nodes, where Vsv still came back by 0.84 and 0.66; at most 0.11 leaked either way. With the sign reversed at depth the leakage reached 0.14 from Vsv into γ and 0.28 from γ into Vsv, at the surface: the smoothed γ cannot follow the reversal, and the surface value of Vsv, which the Rayleigh waves hardly constrain, takes up the rest (with almost no smoothing and damping of γ and no noise it is 0.00). So small γ at depth does not show that the ground is isotropic there.

What was recovered on the two full synthetic examples: [Accuracy](../accuracy.md#inversion-swant-inv-and-checkerboard-swant-checker-part-2).

## See also

- What a checkerboard can and cannot show: [basics, page 6](../basics/6_resolution.md)
- Examples: [areal array](../examples/areal.md), [line](../examples/line.md), [Smoothing weight and checkerboard](../examples/smoothing.md)
- Principle: [methods section 7](../methods/7_resolution.md)
- Settings and options: [checker](../parameters.md#checker-swant-checker), [swant checker](../parameters.md#swant-checker)
