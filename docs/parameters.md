# Parameters

[中文](parameters.zh.md) | English

Every setting of the configuration file, its default and its basis. The template with the same comments is `swant/config_template.yaml` (`swant init` writes a filled-in copy). "Convention" marks a value that is a choice, not a result of theory or a literature value; change it when you have a reason.

## Reading the configuration

The template follows the processing steps, with data-dependent settings first in each section. Defaults in the tables below match the template. “init” means the template contains `null` and initialization suggests a value.

| Template label | When to act | Main settings |
|---|---|---|
| REQUIRED | Supply at initialization | Output directory, raw directory, station table |
| REVIEW | Before first run and when checking each step | Phase velocity range (init defaults to 0.15–3.2 km/s; refine after the first dispersion run), geometry, channel, response, dates, sampling rate, band, lag, segment and sub-stack lengths; F-J reference and distance; inversion band, Vp/Vs, grid and smoothing; computing resources |
| ADVANCED | When results or a physical model justify changes | Correlation stacking, dispersion processing and quality thresholds, inversion damping and bounds, figures |

## Downloading records (`swant download`)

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

## Required inputs

Supply a new configuration filename and the following three paths to `swant init`. A manually written configuration must supply the settings required by each processing step (such as `clean.fs_hz`, the correlation band, lag and segment length). The entries initialized from `null` are indicated below; relative paths are resolved from the configuration file’s directory.

| Key | Meaning |
|---|---|
| `output_dir` | folder for all results, one sub-folder per step |
| `data.raw_dir` | folder of continuous records (any format ObsPy reads, any layout) |
| `data.station_file` | station table with a header (CSV, tab or whitespace-separated), or StationXML; see the station format below |

## data

| Key | Default | Meaning and basis |
|---|---|---|
| `velocity_range_kms` | init | expected phase velocity range [slow, fast] (km/s) of the wave measured; `--velocity` is optional at init, which writes [0.15, 3.2] by default ([0.15, 3.5] for Love waves). A manual configuration must supply a positive increasing range for cc and disp. See the basis below |
| `array` | `"areal"` | array layout: `areal` (2-D array: depth slices, two sections, 2-D checkerboard) or `line` (1-D line: one section along it, no depth slices, 1-D checkerboard along the line) |
| `wave` | `rayleigh` | `rayleigh`: Rayleigh waves on the vertical channel; `love`: Love waves on the transverse component of two horizontal channels (methods section 5). One wave per run, each with its own `output_dir`; init `--wave` |
| `channel` | `"*Z"` | (`wave: rayleigh`) vertical-component channel codes (shell pattern); if several location/channel/rate combinations match one station, the combination with the longest recording duration is selected, with the others reported in the log |
| `horizontal_channels` | `["*[N1]", "*[E2]"]` | (`wave: love`) patterns of the first and the second horizontal channel; both must share location, sampling rate and code except the last letter. The azimuths come from `response` (StationXML), else the SAC header `cmpaz`, else a code ending in N or E; codes ending in 1 and 2 need one of the first two (SEED does not define their direction). Init `--horizontal FIRST SECOND` |
| `response` | `null` | response files (StationXML, RESP, dataless SEED; file or folder): responses are removed to velocity, pre-filter flat over `cc.fmin_hz`–`cc.fmax_hz` (so `swant clean` needs the band then). Needed when the instruments differ; set it explicitly even if the station table is StationXML; identical instrument phase responses cancel and whitening reduces amplitude differences (methods §2). A StationXML file without any response gives the azimuths only (below) |
| `start_date`, `end_date` | `null` | first and last UTC days used, both inclusive; select a continuous interval. A narrower selection of already cleaned days can be used by rerunning CC |
| `exclude_stations` | `[]` | station names omitted by clean and CC. Use full names from the station results table (e.g. `["SY.S001", "SY.S012@2"]`); quote numeric names without a network (e.g. `["001"]`) |

### Station table format

Required columns are `station longitude latitude` (degrees); `network` and `elevation` (metres) are optional. When network is omitted, the station code must occur in only one network in the recordings. For relocated instruments add `start` and `end` columns (UTC date or ISO date-time), one row per location with nonoverlapping epochs. Leave open ends empty; use CSV or tab-separated rows to preserve empty fields. Repeated codes become `NET.STA@1`, `@2`, etc. in time order.

Init selects the run of consecutive UTC dates with the most station-days, counting only days on which at least two stations recorded. The run may begin and end with days of few stations: see the daily counts. The daily counts use the matched stations in that deployment as the denominator and include partial days, estimated from record headers. Check actual valid hours after cleaning. The header-scan remaining time is estimated from the total bytes of scanned files. In `record_index.csv`, `start` and `end` are Unix seconds, with additional UTC string columns. To select N days, edit the dates above; the end is N−1 days after the start (e.g. 2026-01-10 through 2026-01-14 is five days). The selection is a continuous interval.

### Azimuths without responses

Measured azimuths of the horizontal channels go into a StationXML file named in `data.response`, the format that also ObsPy and MSNoise take them from. It needs no response: SWANT then uses the directions and leaves the records as they are. The file must hold every channel used, with its location code. Azimuths are degrees clockwise from true north: add the magnetic declination (east positive) to compass readings. From a table (set the channel codes and the location code `""` to those of the records):

```python
import csv
from obspy.core.inventory import Channel, Inventory, Network, Station

stations = []
for r in csv.DictReader(open("azimuths.csv")):  # network,station,longitude,latitude,azimuth (of the N channel)
    place = dict(latitude=float(r["latitude"]), longitude=float(r["longitude"]), elevation=0.0)
    channels = [
        Channel(code, "", depth=0.0, azimuth=(float(r["azimuth"]) + turn) % 360, dip=0.0, **place)
        for code, turn in (("DPN", 0), ("DPE", 90))
    ]
    stations.append((r["network"], Station(r["station"], channels=channels, **place)))
networks = [Network(n, [s for m, s in stations if m == n]) for n in sorted({n for n, _ in stations})]
Inventory(networks).write("azimuths.xml", format="STATIONXML")
```

### Basis of the initial velocity range

Use a geological map to estimate the softest site class within the array. The classical NEHRP classification ([FEMA 450, 2003, §3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)) gives the lower limits of Vs30 (travel-time average shear velocity in the upper 30 m) as 1500, 760, 360 and 180 m/s for classes A (hard rock), B (rock), C (dense soil/soft rock) and D (stiff soil). Multiply the appropriate lower limit by about 0.9 to estimate the slowest Rayleigh phase velocity (1.35, 0.684, 0.324 and 0.162 km/s, respectively). Class E has Vs30 below 180 m/s and no positive lower limit, and class F requires site-specific assessment. Use local shallow velocity information for these sites. The factor 0.9 approximates the Rayleigh/shear speed ratio in a homogeneous elastic half-space (0.9194 at Poisson's ratio 0.25, [Rayleigh equation](https://web.ics.purdue.edu/~nowack/geos557/lecture15b-dir/lecture15b.htm)). Vs30 is only a proxy for velocities at the wavelengths of interest.

For the fast bound, use the shear velocity in crystalline upper crust a few kilometres deep, about 3.3–3.6 km/s, times 0.9 (about 3.0–3.2 km/s). For example, [Brocher (2005), table 1 and eq. 6](https://doi.org/10.1785/0120050077) give Vs = 3.27, 3.40 and 3.53 km/s for Vp = 6.00, 6.25 and 6.50 km/s. His [USGS OFR 2005-1317, eq. 22](https://pubs.usgs.gov/of/2005/1317/of2005-1317.pdf#page=22) uses Vp = 6.20 km/s at 4 km depth in granite. Choose a wider bound if the mapped geology suggests it.

For a longest pair above 100 km init takes 2.5–4.5 km/s instead: such arrays measure waves of 50 km and more, which sense the whole crust and the upper mantle, and a slow end of 0.15 km/s would give correlation lags of hours. The 100 km is a convention.

Init otherwise defaults to 0.15–3.2 km/s (using approximate bounds from the class D Vs30 lower limit and crystalline upper-crust Vs of about 3.5 km/s, each multiplied by 0.9). The slow end can increase the first correlation lag, segment length and storage. Refine the range after the first dispersion pass using `ccf_sections.png`, `fj_reference.png` and representative group wave packets, retaining slow group arrivals and the late-lag noise window.

For Love waves (`--wave love`) init takes the same shear velocities without the factor 0.9: 0.15–3.5 km/s, and 2.5–4.8 km/s for a longest pair above 100 km. A Love wave travels at a velocity between the lowest shear velocity of the layers and that of the ground below them.

## correlations (instead of step 1)

Only for correlations computed elsewhere; the principles are in [methods section 3](methods.md#correlations-computed-elsewhere-correlationsfolder). `swant init --correlations DIR` replaces `--raw DIR`; fill in `convention`, then start with `swant cc`. Of `cc`, only `fmin_hz`, `fmax_hz`, `maxlag_s`, `max_distance_km` and `notch_hz` apply.

| Key | Default | Meaning and basis |
|---|---|---|
| `folder` | `null` | folder of the SAC files, at any depth: ZZ, or TT with `wave: love`. `null`: correlate the records of `data.raw_dir` |
| `folder_rr` | `null` | `wave: love`: folder of the RR correlations, for the F-J reference; pairs with only one of TT and RR are left out. `null`: `disp.reference` must be `model` or `file` |
| `convention` | required | what the files hold: `C` (cross-correlation), `minus_C`, `dC/dt`, or `minus_dC/dt` (empirical Green's function, Yao et al. 2006). Checked against the data; a mismatch gives a WARNING and changes nothing |
| `positive_lag` | `evla_to_stla` | the way of the waves at positive lags; `stla_to_evla` for the opposite. It decides the direction in `noise_direction.png` and which branch is called positive; the velocities do not change |

What the files need:

- One file per pair and one component per folder. Copies of a pair count once; two different correlations of one pair stop the step.
- `evla evlo stla stlo`: a station is recognised by its position in `data.station_file`, within a tenth of the distance to its nearest neighbour; names in the header are not used. Files of stations not in the table are left out and counted in the log.
- `b`: the lag of the first sample (counted from `o` when that is set), with a sample at lag 0. `b` < 0: two-sided; `b` = 0: one-sided or folded, used for both branches.
- One sampling rate. The shortest file limits `cc.maxlag_s`.

NoisePy and ANCC files have this header. MSNoise exports have neither positions nor names in the header: set the four positions and `b` first, e.g. with ObsPy's `SACTrace`.

## clean (step 1)

| Key | Default | Meaning and basis |
|---|---|---|
| `fs_hz` | init | cleaned sampling rate (Hz), reachable from every raw rate by integer decimation. A lower rate saves storage and time, with `cc.fmax_hz` ≤ 0.4 fs |

The suggested sampling rate is the lowest whole-number rate, reachable from each raw rate by integer decimation, with 0.4 × it at or above 2 v_fast / (median spacing) × (1 + √(ln 2 / 5)): the frequency at which neighbouring stations are two wavelengths apart even at the fastest velocity, the condition that also gives `cc.fmin_hz` from the longest pair. Above it no further pair joins the measurements. It is the highest such rate when none reaches that frequency. Raise it for shallower targets if the correlations stay coherent there. If none exists, init uses the lowest raw rate if every rate is a whole multiple of it; otherwise init stops (organize or resample the input first). Clean reports incompatible station rates before reading any day. Estimated cleaned-array size is station-days × 86400 × fs × 4 bytes.

## cc (step 2)

| Key | Default | Meaning and basis |
|---|---|---|
| `fmin_hz` | init | lower correlation band edge (Hz), suggested from maximum path length, fast velocity and filter width (below) |
| `fmax_hz` | init | upper correlation band edge (Hz), at most 0.4 × `clean.fs_hz`, rounded down to three significant digits in the suggestion. See dispersion results for usable frequencies |
| `maxlag_s` | init | maximum correlation lag (s), including slow group arrivals and the later noise window |
| `segment_s` | init | segment length (s), greater than twice the lag (also after rounding to samples), at least two periods at the low band edge, and containing at least three FFT bins within the band |
| `substack_hours` | 24 | sub-stack length (h), divisor of 24. Default jackknife QC requires at least three usable groups per pair; init can suggest a shorter length |
| `max_distance_km` | `null` | correlate only pairs up to this distance. Each day reads only stations of selected pairs and skips days without a selected pair |
| `notch_hz` | `null` | narrowband spectral lines to notch out of the stacked correlations, zero-phase, `[[f_Hz, half_width_Hz], ...]`; `null`: none. Use the suggested centres and half-widths in the `swant cc` log and check `figures/ccf_spectrum.png`. Select the lines to remove yourself. |
| `overlap` | 0.5 | overlap of segments (Welch averaging; Seats et al. 2012) |
| `max_over_std` | 20 | reject a segment if its detrended absolute peak exceeds this × the station-day median RMS of detrended windows with nonzero residuals (NoisePy, Jiang & Denolle 2020). 0 disables the peak criterion. Gaps and zero residuals after detrending are always excluded. The log gives the share of gap-free segments not used per station |
| `stack_method` | `robust` | stack over the sub-stacks: `robust` (a Huber weight per sub-stack, Huber 1981; Pavlis & Vernon 2010: a disturbed day or hour counts less, the waveform is not altered; equal to `linear` when no sub-stack is downweighted) or `linear` (the mean of all segments, Bensen et al. 2007). See methods section 3 |

See [methods, section 3](methods.md#3-cross-correlation-and-stack-swant-cc) for whitening and spectral-line detection.

### Initialization rules

- Low band edge: a path r_max spanning two wavelengths at the fast velocity v_fast gives f = 2 v_fast / r_max (two-station far field, Bensen et al. 2007; Luo et al. 2015). Allow for Gaussian half-gain width by multiplying by 1 − √(ln 2/5) and round down to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k Hz (the round numbers of inversion frequencies).
- High band edge: 0.4 × the suggested sampling rate, rounded down to three significant digits (anti-alias low-pass at 0.8 × Nyquist). Adjust band and sampling rate using the signal-to-noise ratio, rejection fractions and target band.
- Lag and segment: the suggested lag is r_max / (0.6 v_slow) + 4 / fmin (0.6 is an empirical margin for slow group velocity and four periods allow for the late-lag noise window); the segment is max(2.5 maxlag, 10 / fmin). Both round up to the same round-number sequence.
- Sub-stacks: suggest 24 h if the median overlapping pair recorded together for at least three days; otherwise suggest the longest length estimated to give that pair three groups (minimum 1 h). If no pair has an estimated three hours of overlap, init stops. The log estimates insufficient pairs and storage for each length. Shorter lengths retain shorter overlaps, longer lengths save storage.

### Worked example of suggested values

For a synthetic example, consider 50 stations on rock (class B), a median spacing of 0.15 km, a longest path of 10 km, 200 Hz raw sampling and target depths of about 0.05–1 km.

- Start with velocities 0.68–3.2 km/s. The longest path should be at least two wavelengths for phase velocity, giving a low measurement frequency of about 2 × 3.2 / 10 = 0.64 Hz. Allow for the FTAN Gaussian filter and round down as init does: 0.64 × (1 − √(ln 2 / 5)) ≈ 0.402 Hz, hence `cc.fmin_hz: 0.4`.
- As a depth scale use z ≈ λ/3 = c/(3f). The target endpoints suggest frequencies of order 0.68/(3 × 0.05) = 4.53 Hz and 3.2/(3 × 1) = 1.07 Hz. Keep a wider first correlation band of 0.4–10 Hz to allow for uncertainty and filter edges. At 10 Hz the slow-end wavelength is 0.068 km and two wavelengths fit a 0.15 km path. At lower frequencies longer paths are needed. Init reports the approximate depth span of its suggested correlation band as v_slow/(3 fmax) to v_fast/(3 fmin). For the edited band this is 0.023–2.67 km. Depth sensitivity kernels are broad, and the actual usable dispersion band is usually narrower than the correlation band.
- Set `clean.fs_hz: 25` (200/8) and `cc.fmax_hz: 10` (0.4 × 25). With five complete days, the cleaned samples at 200 Hz would occupy 50 × 5 × 86400 × 200 × 4 bytes ≈ 17.28 GB by init's estimate. At 25 Hz they occupy 2.16 GB, one eighth of that amount. Select a few well-covered days initially.
- The initial lag suggestion is 10/(0.6 × 0.68) + 4/0.4 ≈ 34.5 s, rounded up to `cc.maxlag_s: 40`; `cc.segment_s: 100` follows from max(2.5 × 40, 10/0.4). Allowing slower velocities lengthens the lag and segment, and extending the frequency band downward (lower `cc.fmin_hz`) also lengthens them. A larger fast bound raises init's suggested low-frequency edge because of the two-wavelength requirement.

Determine interpretable depths from dispersion QC and inversion tests. If init reports that the suggested band is too narrow, check the maximum path length, raw sampling rates and local velocity range. The cost of a broad range can be seen on a roughly 19 km array with a fast bound of 3.2 km/s: slow bounds of 0.15 and 0.8 km/s give respective lag/segment lengths of 300/750 s and 75/200 s.

With default jackknife QC, dispersion stops if the total number of sub-stacks is below three; for individual pairs with insufficient coverage the uncertainty cannot be estimated. Increase the coverage or shorten `cc.substack_hours` and rerun cc. Setting `disp.max_jackknife_rel: null` disables this uncertainty criterion; pairs with fewer than three usable groups still have no repeatability estimate.

## disp (step 3)

| Key | Default | Meaning and basis |
|---|---|---|
| `fmin_hz`, `fmax_hz` | `null` | measurement band (Hz); by default the correlation band narrowed to keep the half-gain points of the edge filters inside it. See [methods, sections 5–6](methods.md#5-two-station-phase-and-group-velocities-swant-disp-part-2) for the 1-2-5 grid and inversion frequency selection |
| `reference` | `fj` | `fj` (array F-J spectrum), `model` (1-D or 3-D Vs model), `file` (phase velocity curve); all modes plot F-J, see [methods, section 4](methods.md#4-reference-curve-swant-disp-part-1) |
| `reference_file` | `null` | input file for model/file, formats below. Must be outside `output_dir`; rerun disp after changing it or the `inv.vp_vs_ratio` used by a model reference |
| `fj_band_hz` | `null` | band of F-J picks (`null`: all measurement frequencies; with guides trace the full band before clipping). With an F-J reference this also limits measurable frequencies. Raising the lower edge affects cycle anchoring (methods section 5) |
| `fj_max_distance_km` | `null` | distance cap (km) for the F-J spectrum (`null`: all pairs with data); at least two distinct distances are required. Two-station measurements still use all pairs with data. See [methods, section 4](methods.md#4-reference-curve-swant-disp-part-1) for integration and aliasing |
| `fj_points` | `null` | fundamental-ridge guide points `[[frequency_Hz, velocity_kms], ...]` (one point also uses a nested list). All constrain one ridge, one can suffice if continuous; see snap diagnostics below |
| `fj_window_wavelengths` | 4 | line only: every pair gets its own reference from F-J spectra in windows this many wavelengths long, moved along the line; at least 1, or `null` for one curve. See [methods, section 4](methods.md#local-reference-along-a-line) |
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
| `tomographic_qc` | `true` | phase spatial consistency: fit a smooth slowness map for each frequency, reject travel-time residuals more than 3 robust standard deviations (1.4826 × MAD) from their median, then retain the longest run; skipped where fewer than ten paths or at least as many fitted vertices as paths (Bensen et al. 2008; methods section 5); `false` disables |
| `direction_correction` | `false` | areal arrays, `wave: rayleigh` only: `true` estimates the azimuthal distribution of the noise energy from the correlations and takes its bias off c (Yao & van der Hilst 2009; methods section 5); needs at least 90 accepted pairs at a frequency; group velocities are not corrected |
| `min_points` | 6 | shortest accepted curve (consecutive frequencies; convention) |

### Reference files

- 1-D model (`disp.reference: model`): two columns, depth km and Vs km/s; depths start at zero and increase strictly, and Vs is positive. Comma or whitespace separated, with an optional header.
- 3-D model: a copy of swant inv's `vs_model.csv`; each pair uses the inverse of the mean phase slowness along its straight path (Levshin & Ritzwoller 2001). Both model forward calculations use `inv.vp_vs_ratio` (methods section 4).
- Curve (`disp.reference: file`): two whitespace-separated columns, frequency Hz and phase velocity km/s, at least two rows, distinct positive frequencies and positive velocities; use `#` for comments. Interpolation is linear in ln f and ln c between endpoints without extrapolation. Manual F-J picks can be saved in this format.

With guides, `fj_reference.png` marks the inputs with red crosses, the snapped peaks with filled circles and their shift with a line. Each log line reports the snapped row, peak velocity, velocity shift and number of candidates. The last guide in a row takes precedence; the log marks overridden guides or those outside the pick band. For example, the original line guide at [0.45, 2.6] snaps to 2.88 km/s (+0.28 km/s) in the 0.46 Hz row, nearest of five peaks.

### Dispersion diagnostics

`rejections.png` assigns each pair with correlation data, at each frequency and velocity kind, to accepted or its first flagged reason in the fixed display order; shares sum to 100%. The log counts every applicable flag, so a value can occur in several categories.

| Reason | Meaning |
|---|---|
| `no_data` | The pair has no correlation |
| `no_reference` | No reference curve at this frequency (e.g. outside `disp.fj_band_hz`) |
| `path_short` | The path is shorter than `disp.min_wavelengths` (c) or `disp.group_min_wavelengths` (U) wavelengths (reference and measured c for phase; reference c for group) |
| `no_arrival` | No arrival in the group-velocity window, or an instantaneous frequency too far from the filter centre |
| `snr` | SNR below `disp.snr_min` |
| `cycle_ambiguous` | At the frequency where the cycle count is set, the path exceeds 1/(2 `disp.reference_error`) wavelengths or the group velocity departs from the reference by more than `disp.group_window` |
| `phase_slip` | The phase tracking departs from the prediction by more than `disp.slip_cycles` cycles, or the group velocity implied by the phase velocities disagrees with the measured one |
| `jackknife` | Relative jackknife standard deviation above `disp.max_jackknife_rel`, or unavailable uncertainty |
| `short_run` | The contiguous run is shorter than `disp.min_points` frequencies |
| `not_longest_run` | The pair has a longer accepted run (one run per pair and velocity kind) |
| `tomographic_residual` | Phase travel time inconsistent with a smooth coarse-grid slowness map (Methods §5) |
| `source_direction` | Bias by the noise direction undetermined on this path (`disp.direction_correction`; Methods §5) |

`measurements.h5` stores measurements of all pairs and frequencies, with bit masks `reason` (phase) and `reason_u` (group). `reason_names` converts each mask to names; acceptance requires a zero mask and finite velocity. Rejected values are retained, with NaN where a value could not be measured. For a pair-wise query, substitute actual station names and order from the HDF5 `sta1` and `sta2` arrays:

```python
import h5py
from swant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.S001", "SY.S012"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

## inv (step 4)

| Key | Default | Meaning and basis |
|---|---|---|
| `data` | `phase` | travel times inverted: `phase`, `group` or `both` (phase and/or group velocities of `3_disp/data/dispersion.csv`, of the wave of `data.wave`; Love waves give Vsh, methods §6) |
| `band_hz` | `null` | `[lo, hi]` Hz: only the measurements of `3_disp/data/dispersion.csv` in this band are inverted, e.g. to leave out frequencies with few pairs whose periods would set the depth nodes deeper than the data resolve (check the pairs per period in `4_inv/data/start_fit.csv` and the checkerboard); `null`: all |
| `vp_vs_ratio` | `null` | Vp / Vs of the forward calculation (starting model, inversion, checkerboard, and a model reference of `swant disp`); `null`: Brocher (2005), which gives Vp/Vs about 4.2–5.7 at Vs 0.25–0.4 km/s as in water-saturated sediment; set it (e.g. 1.8) where the near surface is dry; the ratio must be at least √2 (nonnegative Poisson ratio) and applies throughout the model; density stays Brocher's (methods, Limits) |
| `grid_km` | `null` | horizontal node spacing; `null`: median wavelength of all phase measurements in the inversion band (group wavelengths for group-only inversion) / 3 rounded down to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k (lateral resolution ≈ one wavelength, at least three nodes sample it) |
| `depths_km` | `null` | depth nodes; `null`: wavelengths from median velocities over the inversion periods (phase if used, otherwise group); from 0 in steps of max(shortest λ/4, depth/4) to past half the longest λ (Foti et al. 2018 §4.2.3), at round depths (methods §6); the last node is a fixed half-space |
| `start_model_file` | `null` | `depth_km Vs_km/s`, increasing depths from 0, positive Vs, reaching the deepest inversion node; `null`: 1-D inversion of the median curves. A supplied model leaves the start prediction column of `start_fit.csv` blank. Love waves: preferably the starting model of the Rayleigh waves of the array, with its depths in `depths_km` (methods §6) |
| `weight` | 0.15 | dimensionless smoothing weight, scaled to one third of the median wavelength and independent of grid spacing. Larger values yield smoother models. Choose using `swant lcurve` and resolution tests. See methods section 6 for the formula and relation to the original DSurfTomo weight |
| `iterations` | 20 | largest number of iterations of the 3-D inversion; they end earlier once converged (the log says how, methods §6) |
| `damping` | 0.03 | damping of relative velocity perturbation towards the starting model (same dimensionless units as `weight`); keeps nodes without rays near the starting model. Convention |
| `outlier_mad` | 3 | Huber IRLS threshold k × 1.4826 MAD on the relative residuals of a period, phase and group apart (Leys et al. 2013: 3 "very conservative"; pool nearby periods of the same kind when fewer than 20 rows; weight 1 when MAD is zero) |
| `vs_min_kms`, `vs_max_kms` | `null` | Vs bounds; `null`: 0.6 × slowest (rounded down) and 1.4 × fastest Vs of the starting model (rounded up) (convention). Every update is clipped to them; the log reports how many inverted nodes end at a bound |

### Grid and smoothing-weight sweep

Grid dimensions in the log (latitude × longitude) include the fixed outer ring. `vs_model.csv` contains interior horizontal nodes at each depth (a logged 38 × 38 grid yields 36 × 36 rows per depth); the last depth is the fixed half-space.

`swant lcurve` defaults to scanning seven weights: 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2. A custom `--weights` list must have at least three distinct positive weights. A sweep takes roughly the number of weights × an inversion and requires a completed inversion with matching settings. Compare `5_lcurve/figures/lcurve.png` and `5_lcurve/data/lcurve.csv`; revise the range if no corner is found. See [methods, section 6](methods.md#6-3-d-inversion-swant-inv).

### Averaging kernels

`swant resolution` reads the finished `4_inv` and has one option, `--nodes` (default 500): the most nodes evaluated. Every depth is kept and the nodes under the array are thinned evenly in the horizontal; more nodes hardly change the medians per depth or the time. It needs `inv.damping` > 0 and holds a matrix of (number of travel times)² × 8 bytes, 3.8 GB for 21 800. The two examples took 40 s (11 000 travel times) and 7 min (21 800, 81 000 nodes) on 10 cores. See [methods, section 7](methods.md#averaging-kernels-swant-resolution).

## joint (`swant joint`)

Set in the configuration of the Rayleigh waves; needs a finished `swant inv` of both waves with `inv.data: phase` and the same `data.array` and `inv.vp_vs_ratio`. Grid, depth nodes, starting model, Vs smoothing, damping and bounds and the number of iterations are those of the Rayleigh waves' `inv`. See [methods, section 6](methods.md#joint-inversion-of-rayleigh-and-love-waves-swant-joint).

| Key | Default | Meaning and basis |
|---|---|---|
| `love_config` | `null` | the configuration file of the Love waves of the same array (`data.wave: love`, an `output_dir` of its own); relative paths start from this file's folder. Required by `swant joint` only |
| `gamma_weight` | 0.15 | dimensionless smoothing weight of Vsh/Vsv, as `inv.weight` for Vs. On two synthetic arrays with small errors 0.05–0.3 changed the median error of Vsh/Vsv by less than 0.5 percentage points; where the two waves disagree, its ratio to `inv.weight` decides how strong the anomalies come out: try several values of both (methods §6) |
| `gamma_damping` | 0.03 | damping of Vsh/Vsv towards 1. In one-dimensional tests with 10 % of anisotropy the deepest node kept 9 % with 0.03, 4 % with 0.1 and 1.5 % with 0.3 |

Results in `5_joint/data`: `vs_model.csv` (one Vs), `anisotropic_model.csv` (Vsv, Vsh, Vsh/Vsv, the Voigt mean √((2 Vsv² + Vsh²)/3) and the anisotropy 2 (Vsh − Vsv)/(Vsh + Vsv) in percent), both with the DWS of each wave (`dws_*`, 0: the wave has no data at the node), and `fit.csv` (per wave and period: `rms_*` and `mean_*` of the relative travel-time residuals, predicted − observed, in percent, `ratio_*` their weighted mean square relative to the wave inverted alone).

## checker

Options of the command: `--size KM` (required: a checkerboard only speaks for its own cell size, so test several; at least twice the grid spacing of `swant inv`), `--flip-depth KM` (the sign of the pattern reverses below) and `--joint` (test `swant joint` with patterns in Vsv and Vsh/Vsv, in one and in the other; run it with the Rayleigh waves' configuration after `swant inv` of both waves; results in `5_checker_joint_<size>km`). See [methods, section 7](methods.md#7-resolution-test-swant-checker).

| Key | Default | Meaning and basis |
|---|---|---|
| `amplitude` | 0.1 | ±10 % of the starting model; with `--joint` also of Vsh/Vsv = 1 (Hu, Yao & Huang 2020 used 8 % of anisotropy), the same for both so that the leakage reads as a share |
| `noise` | `auto` | per period and velocity kind, the robust standard deviation of the residuals of the 3-D model (1.4826 MAD, s) (Rawlinson & Spakman 2016: noise like the data); with `--joint` of each wave's own inversion; or a number in seconds |

## plots, cores

Figures drawn against frequency switch to period, in axes, titles and labels, when the highest frequency shown is at most 1 Hz (all periods at least 1 s), as regional surface-wave studies present them; the reciprocal is on the top axis of the curves. The configuration and the log stay in Hz.

| Key | Default | Meaning |
|---|---|---|
| `plots.relief` | `auto` | relief under the maps: `auto` uses the `SWANT_RELIEF` environment variable if set, otherwise GMT's `@earth_relief` at the resolution the map needs, 3 arc seconds for a local array (needs internet; maps without relief when not available), a grid file, or `null` |
| `plots.sections` | `true` | areal array: draw the two automatic principal-axis sections (`section_A.png`, `section_B.png`) and their lines on `slices.png` (`false` skips them; line arrays always draw the section along the line) |
| `plots.vs_range_kms` | `null` | colour range of Vs in the sections (`null`: 2–98 % of the model under the stations); each slice has its own colour range |
| `plots.slice_depths_km` | `null` | depths of the map slices (`null`: every inverted depth node, at most 12) |
| `plots.dpi` | 300 | resolution of the PNG figures |
| `cores` | `auto` | `auto`: 80 % of the idle CPUs (others can still work on a shared machine); or a positive integer. `swant init --cores N` uses N for indexing and writes it into the configuration for later steps. Omitting `--cores` keeps `auto` |
