# Changelog

[中文](changelog.zh.md) | English

What is new, what changes the numbers, and what to do when you update. `swant --version` prints your version.

Results of an earlier version can still be used; a step names them in its log. Start again from `swant clean` when all numbers of a paper should come from one version.

## Unreleased

**Added**

- `disp.fj_areal_window_wavelengths` (off by default): in an areal array each pair gets its own reference from F-J spectra of moving circular subarrays; `fj_local_maps.png` shows the reference velocities. It helps where the fundamental mode is the strongest ridge, not where a higher mode is as strong ([manual](manual/4_array_spectrum.md#moving-subarrays-for-an-areal-array)).
- `swant disp` reads measured station-pair dispersion, as CSV or DSurfTomo data, alone or merged with its own measurements, such as two-station curves of earthquakes for longer periods (`dispersion.file`, [existing dispersion](gallery/existing_dispersion.md)).
- `disp.exclude_pairs` leaves out single station pairs; only `swant disp` has to be run again.
- `swant clock` checks the clocks of the stations from the correlations: fixed offsets, drifts and jumps ([clock errors](gallery/clocks.md)).
- `swant clean` writes `station_noise.csv`, the noise level of every station beside that of the array, and names the most unusual stations.
- Checkerboard figures give the recovered share at every depth; the [tutorial](tutorial/checks.md) has a table of depth, period, wavelength and resolution length.
- How to test a suspected low-velocity layer ([starting models](gallery/starting_models.md#if-you-suspect-a-low-velocity-layer)).

**Changed**

- `swant inv` and `swant maps` repeat the warning of `swant disp` when they use frequencies where the two lag sides differ for many pairs, so that these can be left out (`inv.band_hz`).
- The summary of `swant inv` gives the number of Vs values inverted for, beside that of the travel times, and the shallowest depth the data constrain.
- Messages and logs tell bands with a middle below 1 Hz by period, with the frequency for the settings: `2-5 s (0.2-0.5 Hz)`; `spectrogram.png` then has an axis of periods. The other figures already did this. Settings stay in Hz.
- `ccf_waveforms.png`, `ccf_image.png` and `ccf_time_*.png` show the band where the most pairs have a clear wave on both lag sides, instead of the middle one.
- `swant joint` logs the shallowest depth that both waves constrain; Vsh/Vsv above it should not be interpreted.
- The scale bar and the titles of maps lie outside the frame where they would cover stations.
- The depth kernels of Vsh/Vsv in `swant joint` are computed in parallel, with the same results.
- When relief cannot be downloaded, the remaining figures of the run no longer try again.
- When the inversion of a line has not converged, `swant inv` lists the last change of the model at every depth, near the stations and elsewhere.

**Corrected**

- `dispersion.png` no longer cuts off the reference curve; a reference outside `data.velocity_range_kms` does not stretch the axis.
- The spatial check of phase velocities uses only pairs with accepted values. Stations without any no longer change what is accepted elsewhere; **a few values per thousand or fewer change**.
- `swant sources` without a source, and other tables without rows, no longer give a warning of NumPy.

## 4.2.0 (2026-12-26)

**New**

- `swant starts`: repeats the inversion from other starting models and shows how much the result depends on them ([starting models](gallery/starting_models.md)).
- `swant resolution --errors` draws the standard deviation of Vs on maps and sections ([averaging kernels and errors](gallery/averaging_kernels.md)).
- `plots.velocity_colours`: four colour tables for velocities, or one of your own ([compared](gallery/velocity_colours.md)); `plots.contours`: lines of equal velocity on the sections.
- `swant clean` writes the power spectral density of every hour and draws it against time, and the spectrum before and after cleaning.
- `swant checker --flip-depth` takes several depths. For a line array the sign of the pattern also changes with depth unless depths are given.

**Changed**

- **All figures are drawn with GMT**, in one style for local and regional arrays, and written as PNG and as vector PDF. GMT, PyGMT and Python 3.12 or 3.13 are now required: update the environment with `conda env update -f environment.yml`.
- New website: one tutorial with open records from download to tested model, a gallery with the commands of every example, and comparisons with true and published models.
- `swant disp` ends with a warning when no phase velocity was accepted, with the main reasons and what to look at.
- **The one-dimensional starting model of Rayleigh waves is smoother.** Where the average dispersion curve had errors of about 1 %, Vs of the starting model could swing with depth, and the swings stayed in the final model. A thin slow layer is weaker in the new starting model, with about 60 % of its contrast instead of 80 %. **Models change**, most where the starting model swung.
- `swant disp` draws `fj_reference.png` before it measures the pairs, so that a wrong reference can be stopped at once.
- `swant sources` refuses stations along a line, which cannot tell one side of the line from the other.
- When there are too few periods for an inversion, the error lists the frequencies it can take and their numbers of pairs.

**Corrected**

- Correlations from files that were stated to be derivatives but are not: this is now recognised in noisy data too. Before, the log only said that the data do not decide.
- A name in `data.exclude_stations` that no station has stops the step and names similar ones. Before, it was ignored and the station stayed in.
- Correlations from files: those of an excluded station could be taken for those of a station near it.
- Maps no longer wait for the data server of GMT when it is slow or out of reach.
- The sections of the resolution run between the same ends as those of the model.
- Arrays on both sides of the 180° meridian work.
- The warning of a reference curve that rises with frequency also fits steep rises, where the group velocity is negative.
- With guide points (`disp.fj_points`), the F-J ridge uses only the frequencies in `disp.fj_band_hz`. **Results with both settings can change.**
- `disp.group_min_wavelengths` also works below `disp.min_wavelengths`. **Settings of this kind give more group velocities**; the default ones give the same.
- The errors in `dispersion.csv` follow the corrections `disp.direction_correction` and `disp.higher_mode_model`.
- `disp.direction_correction` stops when the correlations come from one-sided files, which do not show from which side the noise comes.
- Settings without a meaning, such as `disp.fmin_hz` above `disp.fmax_hz`, are refused.

## 4.1.0 (2026-12-25)

**New**

- `inv.travel_times: waves`: phase travel times of waves of finite length instead of rays ([when it helps](gallery/wave_travel_times.md)). `swant checker --waves` tests ray inversion with such times.
- `data.topography`: paths along the ground instead of straight lines at sea level ([topography](gallery/topography.md)).
- `swant orient`: compares the azimuths of the horizontal channels with each other ([azimuths](gallery/azimuths.md)).
- `disp.higher_mode_model`: takes the bias by the first higher mode off the velocities ([higher mode](gallery/higher_mode.md)).
- `inv.qs`: takes the dispersion of attenuation out of Vs ([attenuation](gallery/attenuation.md)).
- `swant resolution --errors`: the standard deviation of Vs that comes from the errors of the travel times.
- `swant joint` writes the depths from which Vsh/Vsv comes.
- `swant disp` warns of frequencies where the positive and negative lags disagree.

**Changed**

- An inversion ends when an update no longer lowers the objective, usually after fewer iterations.
- A step notices raw records and correlation files that were changed after it had read them.
- The later steps run without the raw records.
- Vs stays below 6.8 km/s, where Brocher's (2005) relations end. A model beyond it, for instance one in m/s, is refused; before, the calculation did not end.

**Corrected**

- Correction for noise from one side: longer paths keep their values, and the group arrival follows the corrected velocity. **Corrected velocities change.**
- With guide points (`disp.fj_points`), the F-J ridge leaves out frequencies at which the spectrum does not show it. Before, a pick was forced there; at the lowest frequencies this could draw the ridge onto weak peaks, and on a line spoil the reference of every pair. **Results with guide points can change; check `fj_reference.png` of earlier ones.**
- The F-J spectrum of Love waves is no longer disturbed by stations very close to each other.
- The inversion keeps all noticeable sensitivities on fine grids (tens of metres). **Models of small arrays change slightly.**
- The depth range of the averaging kernels is computed from the layers that the nodes stand for.
- Vertical channels are recognised by a dip beyond 45° when their polarity is set.
- Frequencies outside the band of an instrument response no longer give empty records.
- When only the figures of a step fail, its results are kept, and `swant figures` draws them later.

After the update, run `swant cc` again for correlations measured on one side only.

## 4.0.0 (2026-12-24)

The program is now called SWANT; it was `lant`.

**Updating from `lant`**

- Remove the old package first: `pip uninstall lant`. Create the environment anew from `environment.yml`; it is now called `swant`.
- In a clone updated with `git pull`, delete the compiled files `swant/**/*.nbi` and `swant/**/*.nbc`.
- The command is `swant`, the environment variable `SWANT_RELIEF`. `lant` still runs in this release and names the new command.
- `swant clean` does all days again on results of an earlier version.

**New**

- [Love waves](gallery/love.md), and the [joint inversion](gallery/radial_anisotropy.md) with Rayleigh waves for radial anisotropy.
- [Velocity maps of single periods](gallery/velocity_maps.md), a [search for local noise sources](gallery/noise_sources.md), and [correlations computed elsewhere](gallery/existing_correlations.md) as input.
- [Correction for uneven noise](gallery/noise_direction.md), and a check of the reference curve against the group velocities.
- `swant figures` draws the figures again without computing; [Python functions](api.md).

**Changed**

- Up to 20 iterations of the inversion by default (6 before); the log says whether they converged.
- `swant lcurve` recommends a weight only where the curve has a corner.

**Corrected**

- Results were still used after a change of `data.array`, of the starting model file or of the source of the correlations.

## Earlier versions

- **3.11** (2026-12-22): `swant download`, `swant resolution`, and a reference curve that changes along a line.
- **3.9** (2026-12-20): values that do not fit a smooth map of their frequency are rejected, which removes most wrong cycle counts.
- **3.8** (2026-12-19): narrow spectral lines are found and notches suggested.
- **3.7** (2026-12-19): the smoothing no longer depends on the grid spacing; `inv.weight` is 0.15 by default.
- **3.5** (2026-12-17): robust stack, Modified F-J spectrum, inversion of relative residuals. An `inv.weight` of an earlier version cannot be carried over.
- **3.0** (2026-11-27): one command per step. Projects of 2.x are not read.

The full lists are in the [release notes](https://github.com/Shubin-Wei/SWANT/releases).
