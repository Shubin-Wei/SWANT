# Parameters

[中文](parameters.zh.md) | English

Every setting of the configuration file, its default and its basis. The template with the same comments is `swant/config_template.yaml` (`swant init` writes a filled-in copy). "Convention" marks a value that is a choice, not a result of theory or a literature value; change it when you have a reason.

The tables follow the order of the configuration file; the options that are given on the command line come last. File formats are in [Input and output files](files.md), and the rules behind the suggested values in [How `swant init` chooses its suggestions](init_rules.md).

## Reading the configuration

The template follows the processing steps, with data-dependent settings first in each section. Defaults in the tables below match the template. “init” means the template contains `null` and initialization suggests a value.

| Template label | When to act | Main settings |
|---|---|---|
| REQUIRED | Supply at initialization | Output directory, raw directory, station table |
| REVIEW | Before first run and when checking each step | Phase velocity range (init defaults to 0.15–3.2 km/s; refine after the first dispersion run), geometry, channel, response, dates, sampling rate, band, lag, segment and sub-stack lengths; F-J reference and distance; inversion band, Vp/Vs, grid and smoothing; computing resources |
| ADVANCED | When results or a physical model justify changes | Correlation stacking, dispersion processing and quality thresholds, inversion damping and bounds, figures |

## Required inputs

Supply a new configuration filename and the following three paths to `swant init`. A manually written configuration must supply the settings required by each processing step (such as `clean.fs_hz`, the correlation band, lag and segment length). The entries initialized from `null` are indicated below; relative paths are resolved from the configuration file’s directory.

| Key | Meaning |
|---|---|
| `output_dir` | folder for all results, one sub-folder per step |
| `data.raw_dir` | folder of continuous records (any format ObsPy reads, any layout) |
| `data.station_file` | station table with a header (CSV, tab or whitespace-separated), or StationXML; see the [station table](files.md#station-table) |

## data

| Key | Default | Meaning and basis |
|---|---|---|
| `velocity_range_kms` | init | expected phase velocity range [slow, fast] (km/s) of the wave measured; `--velocity` is optional at init, which writes [0.15, 3.2] by default ([0.15, 3.5] for Love waves). A manual configuration must supply a positive increasing range for cc and disp. See the [basis](init_rules.md#velocity-range) |
| `array` | `"areal"` | array layout: `areal` (2-D array: depth slices, two sections, 2-D checkerboard) or `line` (1-D line: one section along it, no depth slices, 1-D checkerboard along the line) |
| `wave` | `rayleigh` | `rayleigh`: Rayleigh waves on the vertical channel; `love`: Love waves on the transverse component of two horizontal channels ([methods section 5b](methods/5b_love_waves.md)). One wave per run, each with its own `output_dir`; init `--wave` |
| `channel` | `"*Z"` | (`wave: rayleigh`) vertical-component channel codes (shell pattern); if several location/channel/rate combinations match one station, the combination with the longest recording duration is selected, with the others reported in the log |
| `horizontal_channels` | `["*[N1]", "*[E2]"]` | (`wave: love`) patterns of the first and the second horizontal channel; both must share location, sampling rate and code except the last letter. The azimuths come from `response` (StationXML), else the SAC header `cmpaz`, else a code ending in N or E; codes ending in 1 and 2 need one of the first two (SEED does not define their direction). Init `--horizontal FIRST SECOND` |
| `response` | `null` | response files (StationXML, RESP, dataless SEED; file or folder): responses are removed to velocity, pre-filter flat over `cc.fmin_hz`–`cc.fmax_hz` (so `swant clean` needs the band then). Needed when the instruments differ; set it explicitly even if the station table is StationXML; identical instrument phase responses cancel and whitening reduces amplitude differences ([methods section 2](methods/2_cleaning.md)). A StationXML file without any response gives the azimuths only ([azimuths without responses](files.md#azimuths-without-responses)) |
| `topography` | `null` | NetCDF grid of elevations in metres, longitude and latitude in degrees, that holds all stations: `swant disp`, `inv` and `maps` then take the paths along the ground. For slopes beyond about 0.1 ([methods section 5](methods/5_dispersion.md#steep-ground-datatopography)) |
| `start_date`, `end_date` | `null` | first and last UTC days used, both inclusive; select a continuous interval. A narrower selection of already cleaned days can be used by rerunning CC |
| `exclude_stations` | `[]` | station names omitted by clean and CC. Use full names from the station results table (e.g. `["SY.S001", "SY.S012@2"]`); quote numeric names without a network (e.g. `["001"]`) |

- [Station table](files.md#station-table) and [azimuths without responses](files.md#azimuths-without-responses)
- [Basis of the initial velocity range](init_rules.md#velocity-range) and [choice of the dates](init_rules.md#dates)

## correlations (instead of step 1)

Only for correlations computed elsewhere; the principles are in [methods section 3](methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder). `swant init --correlations DIR` replaces `--raw DIR`; fill in `convention`, then start with `swant cc`. Of `cc`, only `fmin_hz`, `fmax_hz`, `maxlag_s`, `max_distance_km` and `notch_hz` apply.

| Key | Default | Meaning and basis |
|---|---|---|
| `folder` | `null` | folder of the SAC files, at any depth: ZZ, or TT with `wave: love`. `null`: correlate the records of `data.raw_dir` |
| `folder_rr` | `null` | `wave: love`: folder of the RR correlations, for the F-J reference; pairs with only one of TT and RR are left out. `null`: `disp.reference` must be `model` or `file` |
| `convention` | required | what the files hold: `C` (cross-correlation), `minus_C`, `dC/dt`, or `minus_dC/dt` (empirical Green's function, Yao et al. 2006). Checked against the data; a mismatch gives a WARNING and changes nothing |
| `positive_lag` | `evla_to_stla` | the way of the waves at positive lags; `stla_to_evla` for the opposite. It decides the direction in `noise_direction.png` and which branch is called positive; the velocities do not change |

What the files must hold is in [Input files](files.md#correlations-computed-elsewhere).

## clean (step 1)

| Key | Default | Meaning and basis |
|---|---|---|
| `fs_hz` | init | cleaned sampling rate (Hz), reachable from every raw rate by integer decimation. A lower rate saves storage and time, with `cc.fmax_hz` ≤ 0.4 fs |

How the suggested rate is found: [sampling rate](init_rules.md#sampling-rate).

## cc (step 2)

| Key | Default | Meaning and basis |
|---|---|---|
| `fmin_hz` | init | lower correlation band edge (Hz), suggested from maximum path length, fast velocity and filter width ([rules](init_rules.md#band-lag-segment-and-sub-stack-length)) |
| `fmax_hz` | init | upper correlation band edge (Hz), at most 0.4 × `clean.fs_hz`, rounded down to three significant digits in the suggestion. See dispersion results for usable frequencies |
| `maxlag_s` | init | maximum correlation lag (s), including slow group arrivals and the later noise window |
| `segment_s` | init | segment length (s), greater than twice the lag (also after rounding to samples), at least two periods at the low band edge, and containing at least three FFT bins within the band |
| `substack_hours` | 24 | sub-stack length (h), divisor of 24. Default jackknife QC requires at least three usable groups per pair; init can suggest a shorter length |
| `max_distance_km` | `null` | correlate only pairs up to this distance. Each day reads only stations of selected pairs and skips days without a selected pair |
| `notch_hz` | `null` | narrowband spectral lines to notch out of the stacked correlations, zero-phase, `[[f_Hz, half_width_Hz], ...]`; `null`: none. Use the suggested centres and half-widths in the `swant cc` log and check `figures/ccf_spectrum.png`. Select the lines to remove yourself. |
| `overlap` | 0.5 | overlap of segments (Welch averaging; Seats et al. 2012) |
| `max_over_std` | 20 | reject a segment if its detrended absolute peak exceeds this × the station-day median RMS of detrended windows with nonzero residuals (NoisePy, Jiang & Denolle 2020). 0 disables the peak criterion. Gaps and zero residuals after detrending are always excluded. The log gives the share of gap-free segments not used per station |
| `stack_method` | `robust` | stack over the sub-stacks: `robust` (a weight per sub-stack, the square of the Huber weight, Huber 1981; Pavlis & Vernon 2010: a disturbed day or hour counts less, the waveform is not altered; equal to `linear` when no sub-stack is downweighted) or `linear` (the mean of all segments, Bensen et al. 2007). See [methods section 3](methods/3_correlation.md) |

See [methods, section 3](methods/3_correlation.md) for whitening and spectral-line detection.

How the band, lag, segment and sub-stack length are suggested, with a worked example: [How `swant init` chooses its suggestions](init_rules.md#band-lag-segment-and-sub-stack-length).

## disp (step 3)

| Key | Default | Meaning and basis |
|---|---|---|
| `fmin_hz`, `fmax_hz` | `null` | measurement band (Hz); by default the correlation band narrowed to keep the half-gain points of the edge filters inside it. See [methods, sections 5–6](methods/5_dispersion.md) for the 1-2-5 grid and inversion frequency selection |
| `reference` | `fj` | `fj` (array F-J spectrum), `model` (1-D or 3-D Vs model), `file` (phase velocity curve); all modes plot F-J, see [methods, section 4](methods/4_reference.md) |
| `reference_file` | `null` | input file for model/file, [formats](files.md#reference-files-for-swant-disp). Must be outside `output_dir`; rerun disp after changing it or the `inv.vp_vs_ratio` used by a model reference |
| `fj_band_hz` | `null` | band of F-J picks (`null`: all measurement frequencies; guide points outside it are not used). With an F-J reference this also limits measurable frequencies. Raising the lower edge affects cycle anchoring ([methods section 5](methods/5_dispersion.md)) |
| `fj_max_distance_km` | `null` | distance cap (km) for the F-J spectrum (`null`: all pairs with data); at least two distinct distances are required. Two-station measurements still use all pairs with data. See [methods, section 4](methods/4_reference.md) for integration and aliasing |
| `fj_points` | `null` | fundamental-ridge guide points `[[frequency_Hz, velocity_kms], ...]` (one point also uses a nested list). All constrain one ridge, one can suffice if continuous; see [snap diagnostics](files.md#reference-files-for-swant-disp) |
| `fj_window_wavelengths` | 4 | line only: every pair gets its own reference from F-J spectra in windows this many wavelengths long, moved along the line; at least 1, or `null` for one curve. See [methods, section 4](methods/4_reference.md#local-reference-along-a-line) |
| `fj_smoothness` | 10 | Penalty per squared speed step in automatic ridge picking, with speed in km/s. Use 0 for independent maxima. Guide points take precedence. |
| `fj_method` | `mfj` | F-J transform kernel: `mfj` (Modified F-J with Hankel function H₀⁽¹⁾, Xi et al. 2021; suppresses crossed artifacts) or `fj` (classic J₀ transform, Wang et al. 2019) |
| `alpha_mode` | `wavelength` | Gaussian filter width α: `wavelength` (scales with the square root of the wavelength count initially and linearly after isolation, bounded to 5–50) or `distance` (EGFAnalysisTimeFreq distance table) |
| `phase_match_isolate` | `true` | two-pass AFTAN phase-matched time-domain isolation of the fundamental mode before measuring U and c (Levshin & Ritzwoller 2001) |
| `branch` | `symmetric` | lags measured: `symmetric`, the average of the positive and the time-reversed negative lags (Bensen et al. 2007); `stronger`, per pair the branch with the higher signal-to-noise ratio (Yang & Ritzwoller 2008), a fallback only for noise from one side so strong that few pairs are left (see `2_cc/figures/noise_direction.png` and the `branches` lines of the log). It does not remove the 1/cos θ speed-up of noise arriving at an angle θ to the path. |
| `group_window` | 0.3 | with w equal to this value, the main ridge search spans max(0.5, 1−2w) to 1+w times the reference group velocity (default 0.5–1.3); deviations beyond ±w are penalized and the cycle-count anchor must be within ±w. Jackknife group arrivals use a symmetric window centred on the full-stack arrival. |
| `snr_min` | 10 | lowest SNR of the arrival (Bensen et al. 2007; Lin et al. 2008; EGFAnalysisTimeFreq, Yao et al. 2006, uses 5). On a line with local references, 5 is worth trying |
| `min_wavelengths` | 2 | shortest path in wavelengths for phase velocity c (checked with reference c and again with measured c) (EGFAnalysisTimeFreq default, with 2–3 in its manual for the far-field expression; Bensen et al. 2007: 3; Luo et al. 2015: 1–2) |
| `group_min_wavelengths` | 3 | shortest path in reference phase wavelengths for group velocity U (Bensen et al. 2007, sect. 5) |
| `max_jackknife_rel` | 0.02 | largest jackknife standard deviation / c, and / U for the group velocity, assessing temporal repeatability (convention; `null`: not used) |
| `reference_error` | 0.1 | assumed largest error of the reference; the cycle count is set only where the path is at most 1/(2 × this) wavelengths (theory: half a branch spacing) |
| `slip_cycles` | 0.3 | a phase jump larger than this fraction of a cycle ends the curve (AFTAN) |
| `tomographic_qc` | `true` | phase spatial consistency: fit a smooth slowness map for each frequency, reject travel-time residuals more than 3 robust standard deviations (1.4826 × MAD) from their median, then retain the longest run; skipped where fewer than ten paths or at least as many fitted vertices as paths (Bensen et al. 2008; [methods section 5](methods/5_dispersion.md)); `false` disables |
| `direction_correction` | `false` | areal arrays, `wave: rayleigh` only: `true` estimates the azimuthal distribution of the noise energy from the correlations and takes its bias off c (Yao & van der Hilst 2009; [methods section 5](methods/5_dispersion.md)); needs at least 90 accepted pairs at a frequency; group velocities are not corrected |
| `higher_mode_model` | `null` | `wave: rayleigh` only: a copy of `4_inv/data/vs_model.csv` of a first `swant inv`, kept outside `output_dir`; the bias by the first higher mode is computed with it and taken off c ([methods section 5](methods/5_dispersion.md#first-higher-mode-phase-only)). Not together with `direction_correction` or `data.topography` |
| `min_points` | 6 | shortest accepted curve (consecutive frequencies; convention) |

The formats of the reference files are in [Input files](files.md#reference-files-for-swant-disp), and the reasons for which values are rejected in [Output files](files.md#why-a-value-was-rejected).

## inv (step 4)

| Key | Default | Meaning and basis |
|---|---|---|
| `data` | `phase` | travel times inverted: `phase`, `group` or `both` (phase and/or group velocities of `3_disp/data/dispersion.csv`, of the wave of `data.wave`; Love waves give Vsh, [methods section 6](methods/6_inversion.md)) |
| `band_hz` | `null` | `[lo, hi]` Hz: only the measurements of `3_disp/data/dispersion.csv` in this band are inverted, e.g. to leave out frequencies with few pairs whose periods would set the depth nodes deeper than the data resolve (check the pairs per period in `4_inv/data/start_fit.csv` and the checkerboard); `null`: all |
| `vp_vs_ratio` | `null` | Vp / Vs of the forward calculation (starting model, inversion, checkerboard, and the models of `swant disp`: `reference: model`, `higher_mode_model`; rerun it after a change); `null`: Brocher (2005), which gives Vp/Vs about 4.2–5.7 at Vs 0.25–0.4 km/s as in water-saturated sediment; set it (e.g. 1.8) where the near surface is dry; the ratio must be at least √2 (nonnegative Poisson ratio) and applies throughout the model; density stays Brocher's ([Limits](limits.md)) |
| `qs` | `null` | quality factor Q of S waves: a number, or `[[depth_km, Q], ...]`, linear in between; the dispersion it causes is taken out of the velocities before the inversion ([methods section 6](methods/6_inversion.md#attenuation)); `null`: elastic. It is not applied to a model reference of `swant disp` or to `swant maps` |
| `qs_reference_hz` | `null` | with `qs`: the frequency at which the resulting Vs holds; `null`: 1 Hz |
| `grid_km` | `null` | horizontal node spacing; `null`: median wavelength of all phase measurements in the inversion band (group wavelengths for group-only inversion) / 3 rounded down to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k (lateral resolution ≈ one wavelength, at least three nodes sample it) |
| `depths_km` | `null` | depth nodes; `null`: wavelengths from median velocities over the inversion periods (phase if used, otherwise group); from 0 in steps of max(shortest λ/4, depth/4) to past half the longest λ (Foti et al. 2018 §4.2.3), at round depths ([methods section 6](methods/6_inversion.md)); the last node is a fixed half-space |
| `start_model_file` | `null` | `depth_km Vs_km/s`, increasing depths from 0, positive Vs, reaching the deepest inversion node; `null`: 1-D inversion of the median curves. A supplied model leaves the start prediction column of `start_fit.csv` blank. Love waves: preferably the starting model of the Rayleigh waves of the array, with its depths in `depths_km` ([methods section 6](methods/6_inversion.md)) |
| `travel_times` | `rays` | phase travel times and their derivatives: `rays`, or `waves`, which keeps bodies up to about a wavelength wide from coming out too weak and takes longer ([methods section 6](methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)). Group travel times are always those of rays. Not together with `data.topography` |
| `weight` | 0.15 | dimensionless smoothing weight, scaled to one third of the median wavelength and independent of grid spacing. Larger values yield smoother models. Choose using `swant lcurve` and resolution tests. See [methods section 6](methods/6_inversion.md) for the formula and relation to the original DSurfTomo weight |
| `iterations` | 20 | largest number of iterations of the 3-D inversion; they end earlier once converged (the log says how, [methods section 6](methods/6_inversion.md)) |
| `damping` | 0.03 | damping of relative velocity perturbation towards the starting model (same dimensionless units as `weight`); keeps nodes without rays near the starting model. Convention |
| `outlier_mad` | 3 | Huber IRLS threshold k × 1.4826 MAD on the relative residuals of a period, phase and group apart (Leys et al. 2013: 3 "very conservative"; pool nearby periods of the same kind when fewer than 20 rows; weight 1 when MAD is zero) |
| `vs_min_kms`, `vs_max_kms` | `null` | Vs bounds; `null`: 0.6 × slowest (rounded down) and 1.4 × fastest Vs of the starting model (rounded up, at most 6.8 km/s: above it Brocher's (2005) relations give no physical Vp) (convention). Every update is clipped to them; the log reports how many inverted nodes end at a bound |

## joint (`swant joint`)

Set in the configuration of the Rayleigh waves; needs a finished `swant inv` of both waves with `inv.data: phase` and the same `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz`. Grid, depth nodes, starting model, Vs smoothing, damping and bounds and the number of iterations are those of the Rayleigh waves' `inv`. See [methods, section 6b](methods/6b_joint_inversion.md).

| Key | Default | Meaning and basis |
|---|---|---|
| `love_config` | `null` | the configuration file of the Love waves of the same array (`data.wave: love`, an `output_dir` of its own); relative paths start from this file's folder. Required by `swant joint` only |
| `gamma_weight` | 0.15 | dimensionless smoothing weight of Vsh/Vsv, as `inv.weight` for Vs. Where the two waves disagree, its ratio to `inv.weight` decides how strong the anomalies come out: try several values of both ([methods section 6b](methods/6b_joint_inversion.md)) |
| `gamma_damping` | 0.03 | damping of Vsh/Vsv towards 1. In one-dimensional tests with 10 % of anisotropy the deepest node kept 9 % with 0.03, 4 % with 0.1 and 1.5 % with 0.3 |

The result files are described in [Output files](files.md#5_joint).

## checker (`swant checker`)

| Key | Default | Meaning and basis |
|---|---|---|
| `amplitude` | 0.1 | ±10 % of the starting model; with `--joint` also of Vsh/Vsv = 1 (Hu, Yao & Huang 2020 used 8 % of anisotropy), the same for both so that the leakage reads as a share |
| `noise` | `auto` | per period and velocity kind, the robust standard deviation of the residuals of the 3-D model (1.4826 MAD, s) (Rawlinson & Spakman 2016: noise like the data); with `--joint` of each wave's own inversion; or a number in seconds |

The cell size is given on the command line ([below](#swant-checker)).

## cores, plots

Figures drawn against frequency switch to period, in axes, titles and labels, when the highest frequency shown is at most 1 Hz (all periods at least 1 s), as regional surface-wave studies present them; the reciprocal is on the top axis of the curves. The configuration and the log stay in Hz.

| Key | Default | Meaning |
|---|---|---|
| `plots.relief` | `auto` | relief under the maps: `auto` uses the `SWANT_RELIEF` environment variable if set, otherwise GMT's `@earth_relief` at the resolution the map needs, 3 arc seconds for a local array (needs internet; maps without relief when not available), a grid file, or `null` |
| `plots.sections` | `true` | areal array: draw the two automatic principal-axis sections (`section_A.png`, `section_B.png`) and their lines on `slices.png` (`false` skips them; line arrays always draw the section along the line) |
| `plots.vs_range_kms` | `null` | colour range of Vs in the sections (`null`: 2–98 % of the model under the stations); each slice has its own colour range |
| `plots.slice_depths_km` | `null` | depths of the map slices (`null`: every inverted depth node, at most 12) |
| `plots.dpi` | 300 | resolution of the PNG figures |
| `cores` | `auto` | `auto`: 80 % of the idle CPUs (others can still work on a shared machine); or a positive integer. `swant init --cores N` uses N for indexing and writes it into the configuration for later steps. Omitting `--cores` keeps `auto` |

## Options on the command line

`swant COMMAND --help` lists them all. The following need an explanation.

| Command | What it does | Result folder |
|---|---|---|
| `swant download` | fetch records, responses and a station table from open data centres ([how](howto/download.md)) | chosen with `-o` |
| `swant init` | write the configuration, with values suggested from the records ([how](tutorial/0_prepare.md)) | – |
| `swant clean` | match the stations, clean and decimate the daily records ([step 1](tutorial/1_clean.md)) | `1_clean` |
| `swant orient` | compare the azimuths of horizontal channels ([how](howto/azimuths.md)) | `5_orientation` |
| `swant cc` | correlate and stack the station pairs ([step 2](tutorial/2_correlate.md)) | `2_cc` |
| `swant disp` | measure the phase and group velocities ([step 3](tutorial/3_dispersion.md)) | `3_disp` |
| `swant sources` | look for noise sources near the array ([how](howto/noise_sources.md)) | `5_sources` |
| `swant maps` | velocity maps of single periods ([how](howto/velocity_maps.md)) | `5_maps` |
| `swant inv` | invert the travel times for a 3-D Vs model ([step 4](tutorial/4_inversion.md)) | `4_inv` |
| `swant lcurve` | compare smoothing weights ([how](howto/smoothing_weight.md)) | `5_lcurve` |
| `swant starts` | invert from other starting models ([how](howto/starting_models.md)) | `5_starts` |
| `swant checker` | checkerboard test ([how](howto/checkerboard.md)) | `5_checker_<size>km` |
| `swant resolution` | averaging kernels ([how](howto/averaging_kernels.md)) | `5_resolution` |
| `swant joint` | invert Rayleigh and Love waves together ([how](howto/joint_inversion.md)) | `5_joint` |
| `swant figures` | draw the figures of finished steps again ([how](tutorial/6_reruns.md)) | – |
| `swant export-sac` | write the stacked correlations as SAC files | chosen with `-o` |
| `swant check` | test the installation ([how](installation.md)) | – |

### `swant download`

Optional; given on the command line, not in the configuration.

| Option | Default | Meaning and basis |
|---|---|---|
| `-o` | required | folder for the waveforms, responses and station table |
| `--start`, `--end` | required | first and last UTC day, both included |
| `--network`, `--station` | all | codes, comma-separated, wildcards `*` and `?`. A long station list is sent in several requests |
| `--region` | none | WEST EAST SOUTH NORTH (degrees). `--network` or `--region` must be given |
| `--channel` | HHZ, BHZ, MHZ, EHZ, LHZ, HLZ, BLZ, MLZ, ELZ, LLZ, SHZ, DPZ, GPZ, CPZ, EPZ, SPZ | vertical channels in order of preference; each station gives the first one it has. The seismometer codes follow the order of ObsPy's mass downloader; the geophone codes of nodal arrays (`DPZ` and others) are added |
| `--wave` | rayleigh | `love`: both horizontal channels of one instrument instead of the vertical one; `--channel` then takes patterns such as `HH[NE12]` (default: the instruments above, in the same order) |
| `--provider` | EarthScope | data centres by [ObsPy name](https://docs.obspy.org/packages/obspy.clients.fdsn.html) or address, the preferred one first |
| `--list` | off | only list the stations and the estimated size (stations recording all the time, compressed records of 2 bytes per sample; uncompressed ones, 4 or 8 bytes per sample, take 2–4 times as much, and the station services do not say which a centre holds) |

Gaps are kept, and so are stations less than 1 km apart, which ObsPy drops by default. The response files hold every epoch of the channel.

### `swant lcurve`

`swant lcurve` defaults to scanning seven weights: 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2. A custom `--weights` list must have at least three distinct positive weights. A sweep takes roughly the number of weights × an inversion and requires a completed inversion with matching settings. Compare `5_lcurve/figures/lcurve.png` and `5_lcurve/data/lcurve.csv`; revise the range if no corner is found. See [methods, section 6](methods/6_inversion.md).

### `swant starts`

`swant starts` repeats the inversion of `4_inv` from three other starting models: faster and slower by `--change` percent (default 10) and a straight line between the surface and the half-space. Everything else stays as in `4_inv`, so it takes about three inversions. No common value was found in the literature; 10 is a choice of SWANT. See [the guide](howto/starting_models.md).

### `swant resolution`

`swant resolution` reads the finished `4_inv`. Options: `--nodes N` (default 500: the most nodes evaluated) and `--errors` (also the standard deviation of Vs and its parts, [methods, section 7](methods/7_resolution.md#errors-of-vs-swant-resolution---errors)). Every depth is kept and the nodes under the array are thinned evenly in the horizontal; more nodes hardly change the medians per depth or the time. It needs `inv.damping` > 0 and holds a matrix of (number of travel times)² × 8 bytes, 3.8 GB for 21 800. The two examples took 40 s (11 000 travel times) and 7 min (21 800, 81 000 nodes) on 10 cores. See [methods, section 7](methods/7_resolution.md#averaging-kernels-swant-resolution).

### `swant checker`

Options of the command: `--size KM` (required: a checkerboard only speaks for its own cell size, so test several; at least twice the grid spacing of `swant inv`), `--flip-depth KM` (the sign of the pattern reverses below), `--waves` (phase travel times of waves through the checkerboard, whatever `inv.travel_times`; for cells narrower than about two wavelengths; results in `5_checker_<size>km_waves`) and `--joint` (test `swant joint` with patterns in Vsv and Vsh/Vsv, in one and in the other; run it with the Rayleigh waves' configuration after `swant inv` of both waves; results in `5_checker_joint_<size>km`). See [methods, section 7](methods/7_resolution.md).

```{toctree}
:hidden:

init_rules
```
