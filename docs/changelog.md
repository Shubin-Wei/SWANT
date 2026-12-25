# Changelog

[中文](changelog.zh.md) | English

What matters to a user: what is new, what changes the numbers, and what to do when updating. The full lists are in the [release notes](https://github.com/Shubin-Wei/SWANT/releases). `swant --version` prints your version.

After an update, results made by another version are named when a step reads them. Start again from `swant clean` when a paper needs all numbers from one version.

## Not yet released

**New**

- `inv.travel_times: waves`: phase travel times of waves of finite length instead of rays ([when it helps](howto/wave_travel_times.md)). `swant checker --waves` tests ray inversion with such times.
- `data.topography`: paths along the ground instead of straight lines at sea level ([topography](howto/topography.md)).
- `swant orient`: compares the azimuths of the horizontal channels with each other ([azimuths](howto/azimuths.md)).
- `disp.higher_mode_model`: takes the bias by the first higher mode off the velocities ([higher mode](howto/higher_mode.md)).
- `inv.qs`: takes the dispersion of attenuation out of Vs ([attenuation](howto/attenuation.md)).
- `swant resolution --errors`: the standard deviation of Vs that comes from the errors of the travel times.
- `swant joint` writes the depths from which Vsh/Vsv comes.
- `swant disp` warns of frequencies where the positive and negative lags disagree.

**Changed**

- An inversion ends when an update no longer lowers the objective, usually after fewer iterations.
- A step notices raw records and correlation files that were changed after it had read them.
- The later steps run without the raw records.
- Vs stays below 6.8 km/s, where Brocher's (2005) relations end. A model beyond it, for instance one in m/s, is refused; before, the calculation did not end.

## 4.0.0 (2026-12-24)

The program is now called SWANT; it was `lant`.

**Updating from `lant`**

- Remove the old package first: `pip uninstall lant`. Create the environment anew from `environment.yml`; it is now called `swant`.
- In a clone updated with `git pull`, delete the compiled files `swant/**/*.nbi` and `swant/**/*.nbc`.
- The command is `swant`, the environment variable `SWANT_RELIEF`. `lant` still runs in this release and names the new command.
- `swant clean` does all days again on results of an earlier version.

**New**

- [Love waves](howto/love_waves.md), and the [joint inversion](howto/joint_inversion.md) with Rayleigh waves for radial anisotropy.
- [Velocity maps of single periods](howto/velocity_maps.md), a [search for local noise sources](howto/noise_sources.md), and [correlations computed elsewhere](howto/existing_correlations.md) as input.
- [Correction for uneven noise](howto/noise_direction.md), and a check of the reference curve against the group velocities.
- `swant figures` draws the figures again without computing; [Python functions](api.md).

**Changed**

- Up to 20 iterations of the inversion by default (6 before); the log says whether they converged.
- `swant lcurve` recommends a weight only where the curve has a corner.

**Corrected**

- Results were still used after a change of `data.array`, of the starting model file or of the source of the correlations.

## 3.11.0 (2026-12-22)

- New: `swant download` ([open data centres](howto/download.md)), `swant resolution` ([averaging kernels](howto/averaging_kernels.md)), and for line arrays a reference curve of each part of the line.
- `noise_direction.png` shows the beam power of the noise.
- Corrected: short paths were 1.4–1.9 % slow at the ends of the band. **Measured values and models change.**

## 3.10.0 (2026-12-20)

- `--velocity` of `init` is optional.

## 3.9.0 (2026-12-20)

- Most wrong cycle counts are removed: values that do not fit a smooth map of their frequency are rejected. **Fewer phase velocities are accepted, and far fewer are off by half a cycle.**
- A line checkerboard is averaged over four positions of the pattern.
- Corrected: `clean` could crash with many cores.

## 3.8.0 (2026-12-19)

- `cc` finds narrow spectral lines and suggests notches (`ccf_spectrum.png`). `disp` shows to which peak each guide point moved. `clean` names the stations it does not use, with the reason.

## 3.7.0 (2026-12-19)

- The smoothing of the inversion no longer depends on the grid spacing; `inv.weight` is 0.15 by default. **Models change.**
- Corrected: the reference curve could take meaningless values at the end of the picks.

## 3.6.0 (2026-12-18)

- New rules for leaving out segments and for whitening; the phase measurement ends at a jump of a cycle. **Correlations and velocities change.**
- New: `inv.vp_vs_ratio`, a constant Vp/Vs.

## 3.5.0 (2026-12-17)

- Robust stack, Modified F-J spectrum, and an inversion of relative residuals with dimensionless weights. **An `inv.weight` of an earlier version cannot be carried over.** The inversion is about four times faster.

## 3.4.0 to 3.4.2 (2026-12-10 to 12-12)

- Corrections after several reviews: earlier results were used after a change of settings, and the checkerboard was one node off. **Measurements and models change.**
- New: `lcurve`, the L-curve of the smoothing weight.

## 3.3.0 to 3.3.2 (2026-12-09)

- `disp.snr_min` is 10 instead of 5. In the synthetic tests, less than 1 % of the accepted phase velocities is now off by half a period or more; before, about 7 %.
- New: two examples to run, and the accuracy on synthetic data.

## 3.0.0 to 3.2.0 (2026-11-27 to 12-08)

- Rebuilt with one command per step, each inspected before the next. 3.1 added `clean` and group velocities; since 3.2 a step folder holds the figures, `params.yaml` and `log.txt`, and all other results in `data/`. Projects of 2.x are not read.

## 1.5.0 to 2.0.2 (2026-11-11 to 11-16)

- The first public versions; since 2.0.0 entirely in Python.
