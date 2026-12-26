# Invert Rayleigh and Love waves together

[中文](joint_inversion.zh.md) | English

## What it does

`swant joint` inverts the phase travel times of both waves together: first for one Vs, then for Vsv and the ratio Vsh/Vsv at every node, which measures radial anisotropy.

## When to use it

- You want Vsv, Vsh and radial anisotropy, and `swant inv` has finished for both waves.
- Not when one Vs already fits both waves: then the data do not ask for anisotropy. The first figure below shows it.

## How to run it

Before you start:

- Run steps 0 to 4 for both waves, each with its own configuration and output folder ([Love waves](love_waves.md)).
- In both configurations `inv.data` is `phase`, and `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` are the same.
- Check the azimuths of the horizontal components once more. A wrong azimuth mixes Rayleigh into Love waves, and the fit does not show it.

In the configuration of the Rayleigh waves, name that of the Love waves:

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

The grid, depths, starting model and smoothing of Vs are those of the Rayleigh waves. After running `swant inv` of either wave again, run `swant joint` again; its log warns when the Love waves were inverted with the depth nodes and starting model of an earlier inversion of the Rayleigh waves. The checkerboard runs the joint inversion three times on an areal array and twelve times on a line.

## What to look at

In this order:

1. **`5_joint/figures/fit.png`, `data/fit.csv`** — Does one Vs fit both waves nearly as well as each wave is fitted alone? Then the data do not ask for anisotropy, and you can stop here. How to read the table is in [below](#is-anisotropy-needed-reading-fitcsv-and-fitpng).
2. **`5_checker_joint_<size>km/figures/recovery.png`** — How much of an anomaly of Vsh/Vsv comes back at each depth, and how much of one of Vsv appears as Vsh/Vsv?
3. **`5_joint/figures/anisotropy.png`** — Read it only where both waves have data, and leave out what is listed in [what not to interpret](#what-not-to-interpret): small deviations from 1, the deepest nodes, the top of shallow basins.
4. **`5_joint/log.txt`** — From which depths does Vsh/Vsv at each node come? Below the depth where these centres stop, the values repeat those above ([how deep the ratio can be read](../methods/6b_joint_inversion.md#how-deep-the-ratio-can-be-read)).
5. **Other weights** — Run it again with several values of `joint.gamma_weight` and `inv.weight` and interpret only what stays.

### Is anisotropy needed? Reading `fit.csv` and `fit.png`

They give the relative travel-time residuals per wave and period of each wave inverted alone, of one Vs, and of Vsv with γ.

- One Vs fits both waves nearly as well as each wave is fitted alone (`ratio_one_vs` near 1): the data do not ask for anisotropy, whatever `anisotropy.png` shows.
- One Vs fits clearly worse, and the means (predicted − observed travel time) of the two waves have opposite signs: negative for Rayleigh waves (the model is too fast for them) and positive for Love waves (too slow) is the pattern of Vsh > Vsv, the reverse that of Vsh < Vsv. With γ free both residuals should fall to about those of the waves alone.
- One wave still fits badly with γ free, or only at its longest periods: suspect the measurements of that wave (higher modes, cycle counts, the azimuths of the horizontal components) before the ground.

There is no accepted threshold; as a measure, two synthetic arrays with noise gave for one Vs, rms: 0.3–0.6 % where the true model is isotropic, 1.0–2.3 % where γ is 1.10 and 0.90 in its two halves (0.2–0.5 % with γ free). A gridded model never fits exactly: some extra misfit of one Vs, and some gain from the additional unknowns, is always there.

## Limits

### What not to interpret

- γ within 3 % of 1 (grey contours in `anisotropy.png`), and within 6 % where Vp/Vs and density are not known independently. In isotropic synthetic models with even noise, velocity steps between the depth nodes alone gave up to 2.3 %; with Vp and density off Brocher's relations as well, 4–6 % at 0.06–0.2 km. A true Vp/Vs between 1.6 and 2.5 moved the median of γ by +2 to −4 % on the paths of a measured array, no less at depth (the lowest 5 % of the nodes at 2 km by −12 %). Invert with other values of `inv.vp_vs_ratio` to see how much γ changes.
- With most of the noise from one narrow sector, γ within 4 % of 1 over a layered medium and within about 9 % over lateral structure, also after `disp.direction_correction` of the Rayleigh waves (synthetic arrays, 80 % of the energy from 45°). Noise varying smoothly with azimuth added only about 0.1 % (95 % of the nodes within 0.4 %).
- The top of shallow slow basins: −5 to −8 % appeared there in an isotropic synthetic model.
- Anything smaller or deeper than `swant checker --joint` recovers ([section 7](../methods/7_resolution.md)): it shows for this array how much of an anomaly of γ comes back and how much of one of Vsv appears as γ.
- Nodes that only one of the waves samples (`dws_rayleigh`, `dws_love` in `anisotropic_model.csv`; dashed boundary or lower panels in the figure), and the deepest nodes, where Love waves see little ([section 6](../methods/6_inversion.md#love-waves)) and γ goes back towards 1: 10 % came back as about 6 % there.
- Wrong azimuths of the horizontal components mix Rayleigh into Love waves (two stations both off by δ: about sin²δ of the power, 3 % at 10°, 12 % at 20°; swapped components measure Rayleigh waves for Love waves), and directional noise biases the two waves differently: 1 % in one wave's velocities is about 1 % in γ. Neither can be seen in the fit. Check the azimuths, and correct the Rayleigh waves of an areal array with `disp.direction_correction`; Love waves have no such correction.
- Low or high γ that comes and goes with the smoothing. Where the two waves disagree, the ratio of `joint.gamma_weight` to `inv.weight` decides whether the difference goes into γ or into Vsv. In one measured array 17 % of the surface nodes had γ below 0.8 with the default weights, none with `inv.weight` a quarter as large, and 16 % with both a quarter as large, with similar residuals; in a synthetic model with such low values the weaker `inv.weight` removed them too. Repeat `swant joint` with several values of each weight and interpret only what stays. Values far from 1 at single places are first of all a reason to check the measurements there.
- Thin layers of different velocity are truly anisotropic for long waves (two kinds in equal parts, velocities 20 % apart: 1.7 %; 50 %: 8 %; Backus 1962), so γ by itself does not tell the orientation of minerals or cracks. A tilted axis of symmetry gives a smaller, apparent value.

Group velocities are not used: `inv.data` must be `phase` in both configurations. Azimuthal anisotropy is not considered.

## See also

- Example: [Vsv and Vsh/Vsv](../examples/joint.md)
- Principle, and how deep the ratio can be read: [methods section 6b](../methods/6b_joint_inversion.md)
- Settings: [Parameters](../parameters.md#joint-swant-joint); files: [Output files](../files.md#5_joint)
- Its checkerboard: [methods section 7](../methods/7_resolution.md#checkerboard-of-the-joint-inversion-swant-checker---joint)
