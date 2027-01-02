# Changelog

[中文](changelog.zh.md) | English

`swant --version` prints your version. A correction raises the last number of a version, a new function the middle one. The first one changes when configurations of earlier versions no longer work.

## 1.0.0 (not yet released)

The numbering of the versions starts again with this release; it follows version 4.2.0. Configurations and results of 4.2.0 can still be used.

**Installation**

- SWANT is installed from PyPI with `pip install swant`, in an environment with GMT from conda-forge ([installation](installation.md)). The repository is no longer needed.
- Python 3.12 or newer on Linux, macOS, or Windows with WSL 2.
- The old command `lant` has been removed.

**New functions**

- `swant example`: noise records of an invented array over a known model, to try the program with ([dense array](tutorials/dense.md)).
- `swant twostep`: Vs from the velocity maps, node by node ([two-step inversion](features/inversion.md#two-step-inversion)).
- `swant azimuthal`: Vsv and azimuthal anisotropy of regional networks ([azimuthal anisotropy](features/inversion.md#azimuthal-anisotropy)).
- `swant clock`: clock errors of the stations from the correlations ([clock errors](features/data.md#clock-errors)).
- `swant checker --only`, `--without` and `--recover`: test of one anomaly of the model ([one anomaly](features/tests.md#one-anomaly)).
- Measured station-pair dispersion as input, alone or together with the measurements of SWANT ([existing dispersion](features/data.md#existing-dispersion)).
- Reference curves for parts of an areal array, and from the ZR and RZ correlations ([local references](features/dispersion.md#reference-for-parts-of-an-array)).
- `disp.exclude_pairs` leaves out single station pairs, and `inv.min_pairs` sets the number of pairs a period needs.
- Models are also written as NetCDF files ([files](files.md#4_inv)), and daily correlations as SAC files (`swant export-sac --daily`).

**Checks of the results**

- `swant cc` compares the days of each station and lists those that differ from the rest (`station_days.csv`).
- `swant disp` compares the travel time of a pair with the sum over a station in between, and warns where more than 10 % differ by half a cycle. It also warns where the reference curve is cut off by the velocity range or leaves the clear ridge.
- `swant disp` draws the local references of a line array (`fj_reference_local.png`).
- `swant inv` says whether the data support a low-velocity layer in the starting model.
- `swant maps` gives the random error of the velocities (`sigma_kms`).
- `swant clean` lists the noise level of each station (`station_noise.csv`).

**Changed results**

- **Starting model of `swant inv`.** The average curve at each period is corrected for the pairs that change from period to period. Models change, most where few pairs reach the long periods.
- **Depth of the model.** The fixed half-space now lies at the longest wavelength of the data when `inv.depths_km` is not given.
- `swant init` suggests a lower sampling rate for line arrays, and periods up to 150 s for regional networks.
- The spatial check of the phase velocities uses only pairs with accepted values. A few values per thousand change.
- `disp.higher_mode_model` finds the lowest frequency of the higher mode from the correlations. Results with this setting change near the lowest frequencies.

**Other changes**

- All figures were redrawn. Sections follow the longest direction of the array and the one across it.
- Cleaning, stacking, dispersion and inversion of large arrays need less time or memory.
- `swant download` stops asking a data centre that limits its requests, and continues when run again.

## Earlier versions

- **4.2.0** (2026-12-26): figures drawn with GMT; `swant starts`.
- **4.1.0** (2026-12-25): travel times of waves, topography, `swant orient`, correction for the first higher mode, attenuation.
- **4.0.0** (2026-12-24): the program `lant` is renamed SWANT; Love waves, joint inversion, velocity maps, noise sources, Python functions.
- **3.11** (2026-12-22): `swant download`, `swant resolution`, and a reference curve that changes along a line.
- **3.9** (2026-12-20): velocities that do not fit a smooth map of their frequency are rejected.
- **3.7** (2026-12-19): the smoothing no longer depends on the grid spacing.
