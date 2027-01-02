# Parameters

[中文](parameters.zh.md) | English

`swant init` writes this file with suggested values for your data, and [Preparing data](guide/data.md#settings-to-check) tells which ones to check before the first run. This page shows all settings with their defaults, in the order of the file.

- **REQUIRED**: the file must name it.
- **REVIEW**: depends on your data; `swant init` suggests a value.
- All others (**ADVANCED**) can stay as they are for a first run. `null` means automatic or not used.

Relative paths count from the folder of the configuration file. After a change, run the step of that section and the following ones again.

## Input and output

```yaml
# REQUIRED. Folder for all results, one subfolder per step
output_dir: null
```

## Data

```yaml
data:
  # REQUIRED. Folder of the continuous records, in any arrangement
  raw_dir: null
  # REQUIRED. Station table, or StationXML
  station_file: null
  # REVIEW. Slowest and fastest phase velocity expected, km/s, e.g. [0.4, 3.4]
  velocity_range_kms: null
  # areal: stations over an area; line: stations along a line
  array: areal
  # rayleigh: vertical component; love: two horizontal components
  wave: rayleigh
  # Code of the vertical channel; * stands for any letters
  channel: "*Z"
  # Love waves: codes of the two horizontal channels
  horizontal_channels: ["*[N1]", "*[E2]"]
  # Instrument responses (file or folder), needed when the instruments differ
  response: null
  # Steep ground: NetCDF grid of elevations in metres; paths then follow the ground
  topography: null
  # REVIEW. First day, UTC, e.g. 2024-01-01; null: from the first record
  start_date: null
  # REVIEW. Last day, included; null: to the last record
  end_date: null
  # Stations to leave out, by their full names, e.g. ["XX.S001"]
  exclude_stations: []
```

- `channel`: when several channels of a station match, the one with the longest records is taken.
- `horizontal_channels`: codes ending in 1 and 2 need azimuths, from a StationXML file or the SAC header `cmpaz`, see [Azimuths without responses](files.md#azimuths-without-responses).
- `topography`: for slopes above about 0.1, see [Topography](guide/dispersion.md#topography).

## Correlations of another program

```yaml
correlations:
  # Folder of SAC files, one per pair; null: correlate the records
  folder: null
  # Love waves: folder of the RR correlations
  folder_rr: null
  # REQUIRED with folder. C, minus_C, dC/dt or minus_dC/dt
  convention: null
  # Direction of the waves at positive lags, or stla_to_evla
  positive_lag: evla_to_stla
```

See [Existing correlations](guide/data.md#existing-correlations).

## Cleaning

```yaml
clean:
  # REVIEW. Sampling rate after cleaning, Hz; every rate of the records is a multiple of it
  fs_hz: null
```

## Cross-correlation

```yaml
cc:
  # REVIEW. Lower end of the band, Hz
  fmin_hz: null
  # REVIEW. Upper end of the band, Hz; at most 0.4 x clean.fs_hz
  fmax_hz: null
  # Longest lag, s
  maxlag_s: null
  # Length of the segments, s; more than twice maxlag_s
  segment_s: null
  # Length of a sub-stack, hours (a divisor of 24); each pair needs at least three
  substack_hours: 24
  # Longest distance of a pair, km; null: all pairs
  max_distance_km: null
  # Spectral lines to remove, [[frequency, half width], ...], Hz
  notch_hz: null
  # Also compute ZR and RZ, with the Love-wave configuration of the same array
  horizontal_config: null
  # Overlap of consecutive segments
  overlap: 0.5
  # Leave out segments whose peak exceeds this many times the usual rms; 0: off
  max_over_std: 20.0
  # robust: disturbed sub-stacks count less; linear: plain mean
  stack_method: robust
```

- `fmin_hz`, `fmax_hz`, `maxlag_s`, `segment_s`: suggested by `swant init`, see [the rules](init_rules.md#frequency-band). Raising `fmin_hz` shortens the longest lag that is suggested and can lose the longest pairs.
- `overlap`: Seats et al. (2012). `max_over_std`: NoisePy (Jiang and Denolle 2020). `stack_method`: weights after Huber (1981), see [Cross-correlation](manual/3_correlation.md).

## Dispersion curves of another program

```yaml
dispersion:
  # CSV file, or surfdata.dat of DSurfTomo; null: measure from the correlations
  file: null
  # true: combine the file with the values measured from the correlations
  merge: false
  # DSurfTomo.in with the periods; null: the one beside surfdata.dat
  control_file: null
```

See [Existing dispersion](guide/data.md#existing-dispersion).

## Dispersion

```yaml
disp:
  # Pairs to leave out, e.g. [["XX.S001", "XX.S002"]]
  exclude_pairs: []
  # Lowest frequency measured, Hz; null: from the band of the correlations
  fmin_hz: null
  # Highest frequency measured, Hz; null: from the band of the correlations
  fmax_hz: null
  # fj: from the array spectrum; model: from a Vs model; file: from a curve
  reference: fj
  # File of the model or of the curve
  reference_file: null
  # Band in which the ridge of the spectrum is followed, [low, high], Hz
  fj_band_hz: null
  # Longest pair used for the array spectrum, km
  fj_max_distance_km: null
  # Points near the right ridge, [[Hz, km/s], ...]
  fj_points: null
  # Lines: length of the moving window in wavelengths; null: one curve for all
  fj_window_wavelengths: 4.0
  # Areal arrays: diameter of moving subarrays in wavelengths, e.g. 4; null: one curve
  fj_areal_window_wavelengths: null
  # Smoothness of the ridge; 0: the maximum at every frequency
  fj_smoothness: 10.0
  # ZR-RZ: reference from retrograde motion; null: from the vertical component
  fj_correlations: null
  # mfj: modified F-J spectrum; fj: original one
  fj_method: mfj
  # Width of the filters: wavelength or distance
  alpha_mode: wavelength
  # Isolate the surface wave before the measurement
  phase_match_isolate: true
  # symmetric: mean of both lag sides; stronger: the one with the higher SNR
  branch: symmetric
  # Largest deviation of the group velocity from the reference
  group_window: 0.3
  # Lowest signal-to-noise ratio
  snr_min: 10.0
  # Shortest path for a phase velocity, in wavelengths
  min_wavelengths: 2.0
  # Shortest path for a group velocity, in wavelengths
  group_min_wavelengths: 3.0
  # Largest relative error from the sub-stacks; null: no limit
  max_jackknife_rel: 0.02
  # Largest relative error assumed for the reference curve
  reference_error: 0.1
  # A jump of the phase by more than this many cycles ends the curve
  slip_cycles: 0.3
  # Leave out travel times that do not fit a smooth velocity map
  tomographic_qc: true
  # Areal arrays: correct for noise from one side
  direction_correction: false
  # Copy of a vs_model.csv: correct for the first higher mode
  higher_mode_model: null
  # Fewest consecutive frequencies of a curve
  min_points: 6
```

- `reference` and the settings `fj_…`: see [Reference curve](guide/dispersion.md#reference-curve). `fj_method: mfj` is that of Xi et al. (2021), `fj` that of Wang et al. (2019).
- `fj_correlations: ZR-RZ` (Hu et al. 2020) needs `cc.horizontal_config` and `fj_areal_window_wavelengths`. It cannot be used where the fundamental mode itself is prograde, as under a very soft thick cover ([details](manual/4_array_spectrum.md#the-reference-from-the-zr-and-rz-correlations)).
- `snr_min`, `group_min_wavelengths`: Bensen et al. (2007). On a line, `snr_min: 5` is worth trying.
- `min_wavelengths`: between the 1–2 of Luo et al. (2015) and the 3 of Bensen et al. (2007).
- The reasons for which values are rejected are in [Output files](files.md#why-a-value-was-rejected).

## Inversion

```yaml
inv:
  # Travel times inverted: phase, group or both
  data: phase
  # Band inverted, [low, high], Hz; null: all measurements
  band_hz: null
  # Fewest pairs of a period; null: 50, fewer for small arrays
  min_pairs: null
  # Constant Vp/Vs; null: Vp from Vs after Brocher (2005)
  vp_vs_ratio: null
  # Q of S waves, a number or [[depth, Q], ...], km; null: no attenuation
  qs: null
  # With qs: the frequency at which Vs holds; null: 1 Hz
  qs_reference_hz: null
  # Horizontal grid spacing, km; null: a third of the median wavelength
  grid_km: null
  # Depths of the nodes, km, from 0; null: from the wavelengths
  depths_km: null
  # Starting model, columns depth_km and vs_kms; null: from the average curve
  start_model_file: null
  # rays, or waves for structures as small as the wavelength
  travel_times: rays
  # Smoothing: larger values give a smoother model
  weight: 0.15
  # Most iterations; the inversion ends earlier once it has converged
  iterations: 20
  # Damping towards the starting model
  damping: 0.03
  # Travel times further off than this many standard deviations count less
  outlier_mad: 3.0
  # Lowest Vs allowed, km/s; null: 0.6 x the slowest of the starting model
  vs_min_kms: null
  # Highest Vs allowed, km/s; null: 1.4 x the fastest of the starting model
  vs_max_kms: null
```

- `vp_vs_ratio`: for soft ground Brocher's relations give Vp/Vs of 4–6, as in water-saturated sediments. For dry ground set a constant, for example 1.8.
- `depths_km`: from the surface to the longest wavelength. The last node is a half-space that is not inverted. Figures show fewer depths than the model has, see [Inversion for Vs](manual/6_inversion.md#grid-and-data).
- `weight`: choose it with [`swant lcurve`](guide/resolution.md#smoothing-weight).
- `vs_min_kms`, `vs_max_kms`: the upper limit cannot be above 6.8 km/s, where the relations of Brocher (2005) end. `log.txt` tells how many nodes end at a limit.

## Joint inversion for radial anisotropy

```yaml
joint:
  # REQUIRED for swant joint. Configuration file of the Love waves
  love_config: null
  # Smoothing of Vsh/Vsv
  gamma_weight: 0.15
  # Damping of Vsh/Vsv towards 1
  gamma_damping: 0.03
```

These settings belong in the configuration of the Rayleigh waves, whose grid, depths and starting model are used. See [Radial anisotropy](guide/radial_anisotropy.md).

## Azimuthal anisotropy

```yaml
azimuthal:
  # Smoothing of the anisotropy
  weight: 0.4
  # Damping of the anisotropy towards zero
  damping: 0.03
```

See [Azimuthal anisotropy](guide/azimuthal_anisotropy.md).

## Checkerboard

```yaml
checker:
  # Change of Vs in the cells, 0.1: 10 %
  amplitude: 0.1
  # Noise of the travel times: auto, like the residuals; or a number in seconds
  noise: auto
```

The size of the cells is an option of the [command](commands.md#swant-checker).

## Computer

```yaml
# Number of cores; auto: 80 % of the idle ones
cores: auto
```

## Figures

```yaml
plots:
  # Relief below the maps: auto, downloaded by GMT; a grid file; null: none
  relief: auto
  # Draw vertical sections
  sections: true
  # Ends of your own sections, [[lon, lat, lon, lat], ...]
  section_lines: null
  # Lines of equal velocity on the sections
  contours: false
  # Range of the colours on the sections, [low, high], km/s
  vs_range_kms: null
  # Depths of the maps, km; null: at most six
  slice_depths_km: null
  # Resolution of the PNG files; every figure is also written as PDF
  dpi: 300
```

After a change of these settings, `swant figures -c my.yaml` draws the figures again without any computation.

```{toctree}
:hidden:

init_rules
```
