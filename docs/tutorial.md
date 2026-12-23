# Tutorial: from records to a 3-D model

[中文](tutorial.zh.md) | English

Run one step at a time and inspect its results before continuing. In the commands below, `raw` is your waveform folder, `stations.txt` your station table, and `output` the results folder. Use a new output directory for a new project.

Processing steps write `figures/` (diagnostics), `data/` (results), `log.txt` (progress and warnings), and `params.yaml` (settings, derived values and completion status). GMT/PyGMT is needed for maps and sections. If a map is absent, consult the log and the corresponding CSV table.

## 0. Prepare inputs and configuration

Prepare continuous seismic recordings (e.g. miniSEED or SAC) of the vertical component, or of two horizontal components for [Love waves](#love-waves-optional), and a station table with a header (CSV or whitespace separated), or StationXML. Example station table:

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

Longitude and latitude are in degrees, and elevation is in metres (optional). Network and station codes must match the waveform headers. The network column may be omitted when the station code is unique. See [Parameters](parameters.md) for the table format when instruments have been moved.

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

Replace the three input/output paths with your own. Use the default layout for an areal array, or add `--array line` for a linear array. Without prior Rayleigh-wave phase-velocity information, init uses 0.15–3.2 km/s (2.5–4.5 km/s when the longest pair exceeds 100 km) (stiff soil to crystalline upper crust). If local velocity information is available, give the range with `--velocity SLOW FAST` (km/s). For particularly soft sediments or velocities outside the default range, adjust it using local information. A wide velocity range increases correlation lag, segment length and storage. Refine the range after the first pass using the arrivals and dispersion results in sections 2 and 3.

Init reads record headers, with `headers read` progress, elapsed time and estimated time remaining in the terminal. It reports the selected UTC dates, daily station counts, suggested settings and storage estimates, and writes `my.yaml`. Coverage estimates are based on headers. Check unmatched-station warnings before reading daily counts, whose denominator is the number of matched stations in the selected deployment. Check the actual valid recording times after cleaning.

Open `my.yaml` and review the following before the first run.

- **REQUIRED** Check `output_dir`, `data.raw_dir` and `data.station_file`. Relative paths in the configuration are resolved from the YAML file's directory.
- **REVIEW (records)** Check `data.channel` (default `*Z`), `data.array`, the velocity range and the dates. Supply response files or a directory in `data.response` for mixed instruments. Both dates are inclusive. Use the daily station counts from init to select a continuous interval with good coverage for an initial run.
- **REVIEW (sampling and band)** Check `clean.fs_hz`, `cc.fmin_hz` and `cc.fmax_hz` against the storage estimate and your target. The suggested high-frequency edge is the sampling limit. When reducing the sampling rate, every raw rate must be an integer multiple of it, and `cc.fmax_hz` must be at most 0.4 times it. Keep the suggested lag and segment length initially.
- **REVIEW (time coverage)** Check the terminal's `sub-stack hours` estimates. A sub-stack groups correlations in time for estimating their repeatability (jackknife error). Default quality control requires at least three usable sub-stacks per pair. If you shorten the date range, choose a shorter `cc.substack_hours` (a divisor of 24) to retain sufficient groups for the pairs of interest. Check the updated estimates at the start of cleaning.
- **ADVANCED** Keep the defaults initially. `cores: auto` uses 80 % of the idle cores; set a number to limit it. Set `plots.relief: null` for maps without online relief.

Init requires a new configuration filename. Edit the YAML directly to change an existing configuration. See [example.yaml](../examples/example.yaml) for a complete example and [Parameters](parameters.md) for the basis of the velocity range and the rules for sampling and band suggestions. When ready, run `swant clean -c my.yaml` in section 1.

### Records from open data centres (optional)

`swant download` fetches continuous vertical records of permanent or open temporary networks from FDSN data centres with ObsPy's mass downloader. List the stations and the estimated size first:

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

Run it again without `--list` to download. Both dates are UTC days and included. Select stations by `--network`, `--station` (wildcards allowed) and `--region WEST EAST SOUTH NORTH` (degrees); a network or a region is required. The folder `ci` then holds `waveforms/` (one miniSEED file per station and day), `responses/` (StationXML), `stations.csv` and `download.log`. The last lines name the stations found and the `swant init` command that uses them:

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

- Repeating the command requests only what is missing, and another period can be added to the same folder. `stations.csv` gives the time from the first to the last downloaded day of each station. Use a new folder for another choice of channels.
- A centre may list stations whose records another centre holds. In this example EarthScope has the records of three stations and SCEDC those of the other three. Centres are tried in the order given; see [Parameters](parameters.md#downloading-records-swant-download).
- Check `clean.fs_hz`: init suggests a rate from the station spacing; long periods alone need far less, and high frequencies between widely spaced stations need more.

### Love waves (optional)

Stations with two horizontal channels also give Love waves. Rayleigh and Love waves are two separate runs: one configuration and one output folder each, from the same records and station table.

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

Then run sections 1 to 3 with `-c my_love.yaml`. The differences are:

- **Channels**: `data.horizontal_channels` gives the codes of the two channels (default `*[N1]` and `*[E2]`; `--horizontal FIRST SECOND` for others, e.g. `--horizontal "DPN" "DPE"`). Channels ending in N and E are taken as north and east. Those ending in 1 and 2 need their azimuths, from a StationXML file given with `--response` or the SAC header `cmpaz`; `swant clean` stops and names the stations without one. A wrong azimuth is not detected, so check how the instruments were oriented.
- **`2_cc`**: the figures show the transverse correlations. `stack.h5` holds them as `ccf`, and the radial ones as `ccf_rr`. Some Rayleigh energy remains at short distances. There is no `noise_direction.png`.
- **`3_disp`**: the F-J spectrum uses both components, which removes the Rayleigh waves, so its ridges are Love modes. `disp.direction_correction` is not available. Guide points, band and quality settings are chosen as below, from the Love figures: Love velocities and suitable bands differ from those of Rayleigh waves.

From a data centre, `swant download ... --wave love` fetches both horizontal channels with the responses that hold their azimuths. The basis is in [methods section 5](methods.md#love-waves-datawave-love).

## 1. Clean the recordings

```bash
swant clean -c my.yaml
```

Clean matches records to stations, puts them on a UTC day sampling grid, removes offsets and, if requested, instrument responses, and decimates after low-pass filtering. Gaps are preserved.

The log reports the estimated disk use and number of overlapping pairs with fewer than three sub-stacks for the selected dates. Check these before proceeding. During reading it reports `station-days read`, elapsed and remaining time about once a minute; when the count does not advance it lists the station-days currently being read.

| Inspect in `output/1_clean/` | What to look for and how to respond |
|---|---|
| `figures/stations.png` | Stations should be in their expected locations. Red triangles have cleaned data, open circles were unused. Correct misplaced coordinates and check the log for unused stations. If the map is missing, compare the station table with `data/stations_used.csv`. |
| `data/record_index.csv` | Check `start_utc` and `end_utc` for recorder clock errors. |
| `data/availability.csv`, `log.txt` | Check actual valid recording hours and station coverage against the init estimates. The log gives unused stations, reasons and dates. Investigate missing records, wrong clocks, unreadable files or conflicting sensors. Adjust dates or exclude persistently problematic stations as needed. |

Continue when the stations, timing and coverage are consistent with your deployment. The cleaned daily HDF5 arrays and `stations_used.csv` are the inputs to correlation.

## 2. Cross-correlate and stack

```bash
swant cc -c my.yaml
```

CC splits the cleaned recordings into overlapping segments, screens and whitens them, then correlates the two records of each pair. Stacking combines the correlations over time to enhance repeatable arrivals. Sub-stacks preserve temporal information for the dispersion uncertainty estimate.

Watch the completed days (`day ... [n/N]`), followed by stacking and plotting. Check the station and pair counts and the `segments not used ... per station` and `robust stack` log lines.

| Inspect in `output/2_cc/figures/` | What to look for and how to respond |
|---|---|
| `ccf_sections.png` | In each band, coherent arrivals should move away from zero lag as distance increases, broadly between the velocity guides. Note the distances at which surface waves remain visible, checking the distance and lag limits of each panel. Repeated vertical stripes may indicate narrowband interference. Weak far-offset arrivals at high frequencies are common. |
| `ccf_spectrum.png` | Inspect prominent narrow peaks relative to the local background and the spectral-line warnings in the log. If interference is identified, set `cc.notch_hz` to the appropriate suggested [centre frequency, half-width] pairs, rerun CC and compare the spectrum and arrival moveout. |
| `ccf_time_*.png` | Selected pairs in the middle band: the stack above the sub-stacks against time. Grey shading marks expected signal arrivals, blue the late-lag noise window. Arrivals that stay at the same lag through the record indicate repeatability. The `robust stack` log reports downweighting in the final stack. |
| `noise_direction.png` | Areal arrays: beam power of the noise against the azimuth it comes from and its slowness (radius). Surface waves form a ring at 1/phase velocity; a ring filled on one side indicates directional noise and possible velocity bias (`disp.direction_correction: true` estimates and removes it; methods section 5). Power at the centre is steep body waves or a signal common to the stations. |

If several pairs show anomalies on the same dates, examine the recording coverage in `1_clean/data/availability.csv`. Trim anomalous end days with `data.start_date` and `data.end_date`; for interior anomalies inspect robust downweighting and compare continuous intervals if necessary. Use `data.exclude_stations` for persistent station problems (use full names as in the station results table).

Keep `disp.branch: symmetric` for the first measurements. It averages the positive-lag signal and the reversed negative-lag signal. The `branches` lines of the log report how many eligible pairs exceed the SNR threshold on both branches or only one. Consider `stronger` only when one branch dominates and the symmetric component yields few measurements. Directional noise can bias either choice.

If arrivals are clipped by the maximum lag, increase the lag and segment length and rerun CC. Otherwise continue to dispersion, using the first-pass reference and group arrivals to refine a broad initial velocity range (section 3). See [parameters](parameters.md#cc-step-2) for the window rules, spectral diagnostics and stacking settings.

## 3. Measure dispersion

Dispersion describes how wave speed varies with frequency. Phase velocity c is the speed of phase propagation; group velocity U is the speed of the wave packet. The reference curve guides the selection of the fundamental Rayleigh mode and the phase-cycle branch. By default a frequency–Bessel (F-J) spectrum displays coherent energy as frequency versus phase velocity.

| Band setting | What it controls |
|---|---|
| `cc.fmin_hz`, `cc.fmax_hz` | Correlation processing band. |
| `disp.fmin_hz`, `disp.fmax_hz` | Measurement frequencies, derived inward from the CC band by default. |
| `disp.fj_band_hz` | Frequency range of the F-J reference; its coverage also limits measurements when F-J is the reference. |
| `inv.band_hz` | Accepted measurements selected for inversion. |

For the first F-J spectrum, use all pairs by default. If distant pairs contribute mainly noise, set `disp.fj_max_distance_km` using the visible arrivals in `ccf_sections.png` (this only limits F-J; retain pairs at two or more distinct distances).

```bash
swant disp -c my.yaml
```

During measurement the log reports the F-J reference and `pairs measured: n / N`, followed by phase travel-time spatial quality control and plotting. If there are fewer than three sub-stacks, default jackknife QC stops dispersion. Check recording coverage and choose a shorter `cc.substack_hours`, then rerun CC. See [parameters](parameters.md#cc-step-2).

Inspect the following in `output/3_disp/` in order.

1. **`figures/fj_reference.png`** — The black curve must follow a physically plausible fundamental-mode ridge.

   ![Reading the F-J reference spectrum](figures/fj_guide.png)

   - The fundamental-mode ridge usually lies below the higher modes (labelled in the figure). Distinguish it from low-velocity noise lobes and spatial aliases using ridge continuity, CC arrivals and available prior information.
   - If an automatic pick follows the wrong ridge, choose points on the fundamental mode. Edit this key in the existing `disp` section, keeping the other settings, for example:

     ```yaml
     disp:
       fj_points: [[0.45, 2.6], [2.0, 1.4]]
     ```

     Replace these coordinates with [frequency_Hz, phase_velocity_km/s] points from your own figure. A red cross marks each guide, and a filled circle its snapped peak. If a guide snaps to an unintended peak, move it to a clearer part of the ridge.
   - If the ridge breaks up or becomes spatially aliased (as above 2 Hz in panel b), restrict `disp.fj_band_hz` to the clear band. A line-array alias warning in the log helps choose this limit. If no reliable ridge exists, supply a trusted model or curve as described below.
   - Rerun dispersion after changing the reference and inspect the figure again. See [methods, section 4](methods.md#4-reference-curve-swant-disp-part-1) for reference construction.

2. **`figures/phase_curves.png`, `figures/group_curves.png`** — Look for coherent curves, a plausible median and sufficient pair counts (lower panel) in the target band. Large deviations from the reference or abrupt jumps may indicate phase-cycle errors. Check the 16–84% range and `data/median_vs_reference.csv` against the reference. Smooth curves close to the reference can still contain cycle errors.

3. **`figures/rejections.png`** — Inspect the dominant rejection causes (dark grey is the accepted share). The plot assigns each pair with correlation data to one category per frequency and velocity type; log counts include all flagged causes.

   | Cause | What to check |
   |---|---|
   | `path_short` | Compare with the available path lengths; short paths commonly limit the low frequencies. |
   | `snr`, `no_arrival` | Check CC arrivals, timing and the reference arrival window. |
   | `no_reference` | Check the frequency range covered by the reference. |
   | `cycle_ambiguous`, `phase_slip`, `tomographic_residual` | Check the fundamental ridge, continuity of phase picks and spatial consistency. |
   | `jackknife` | Check the temporal coverage and the repeatability of the sub-stacks. |

   Phase and group velocities have separate quality checks. Retain the thresholds initially. The full reason definitions and pair-wise diagnostic example are in [parameters](parameters.md#dispersion-diagnostics).

4. **`figures/pair_*.png`** — For the example pairs, group picks should follow coherent energy ridges and phase picks continuous phase crests. Check the waveform arrival windows. These figures sample pairs with accepted phase measurements; other pairs can be examined in the stored measurements and exported correlations.

After the first pass, use the CC arrivals, fundamental ridge and group wave packets to refine `data.velocity_range_kms` if appropriate. Ensure that the arrival windows retain the slow group arrivals. A change of velocity range alone allows direct rerunning of dispersion; redraw or rerun CC to update its diagnostic figures. To shorten the correlation lag or segment, follow the [window rules](parameters.md#cc-step-2) and retain the late-lag noise window, then rerun CC and dispersion. If only the measurement band needs narrowing, change `disp.fmin_hz` and `disp.fmax_hz`.

When comparing reruns, the line `against the previous dispersion.csv` reports new and lost values and the proportion of commonly accepted phase travel times that moved by more than half a period (possible cycle-count changes). Inspect the reference and the affected frequency range; if uncertainty remains, exclude the affected band from inversion or increase `disp.reference_error` to restrict anchoring to shorter paths.

Continue when the reference, dispersion curves and coverage are suitable for inversion. `data/dispersion.csv` contains pair-frequency rows with at least one accepted velocity; rejected velocity fields are blank. `measurements.h5` stores the measurements and rejection flags, and `reference.csv` records the reference.

### Updating the reference (optional)

If F-J is clear over only part of the measurement band, restrict the reference to that band and complete the first inversion. To extend measurements, copy the resulting `output/4_inv/data/start_model.csv` to a file beside the configuration (outside `output_dir`), then set:

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

You can also supply a trusted external 1-D Vs model, or a manually picked phase-velocity curve with `reference: file`. See [parameters](parameters.md#disp-step-3) for file formats. Use a saved copy of the 3-D `vs_model.csv` as a model reference at most once, when strong lateral variation makes a 1-D reference unsuitable for some pairs. Use consistent `inv.vp_vs_ratio` settings for the model reference and inversion ([methods, section 4](methods.md#4-reference-curve-swant-disp-part-1)). Remeasure, inspect the new dispersion, then rerun inversion and resolution tests.

## 4. Invert the travel times

Choose `inv.band_hz` from the reliable portion of the phase curves and their pair counts. By default SWANT inverts phase travel times, fits a 1-D starting model to the median dispersion and derives the horizontal spacing and depth nodes. Choose a physically justified `inv.vp_vs_ratio` or starting model if independent site information is available ([methods, section 8](methods.md#8-limits)).

```bash
swant inv -c my.yaml
```

The log gives the minimum pairs per period (5–50, depending on the number of pairs) and the periods retained (at least two per selected velocity kind and three in total). If coverage is insufficient, return to dispersion. During iterations it reports the stages `depth kernels and ray tracing`, `solving the linear system (LSMR)` and residuals. Each stage can take time without new lines. The line `end of the iterations` says whether the inversion converged; after `NOT CONVERGED` with all iterations used, raise `inv.iterations` and compare.

| Inspect in `output/4_inv/` | What to look for and how to respond |
|---|---|
| `figures/start_model.png`, `data/start_fit.csv` | (a) The average measured dispersion (dots) and the curve of the starting model: a poor fit calls for revisiting the measurement band, material properties and starting model. (b) The starting model with the median and the 16–84 % range of the final model: how far the inversion moved from its start. The table gives the number of pairs per period. |
| `figures/residuals.png`, `data/residuals.csv` | Compare starting and final RMS residuals on common retained data and the counts per period. Investigate persistent poor fits by checking dispersion at those periods. |
| `figures/paths.png` | Check where paths constrain the model. A line array shows paths and depth sensitivity along the line. |
| `figures/slices.png`, `figures/section_A.png`, `figures/section_B.png` | Inspect coherent structures in the sampled region (a line array shows section A only; the vertical exaggeration, V.E., is printed on the sections). Compare with `data/vs_model.csv` and its DWS (derivative weight sum, sum of absolute travel-time derivatives for a model node); zero DWS at an inverted node indicates no direct data sensitivity. The last depth is a fixed half-space. Each slice has its own colour range, stretched to its velocities: read the numbers on the colour bar, since variations of 1–2 % also fill the whole scale. |

Read the shortest wavelength and shallowest constrained depth (approximately one third to half of that wavelength) in the log. Shallower nodes mainly represent an average velocity. Interpret structures at depth with resolution tests.

### Choosing a smoothing weight (optional)

If the model needs a smoothing-weight assessment, run:

```bash
swant lcurve -c my.yaml
```

This runs inversions at seven weights by default, reporting each `weight` in the log. Inspect `output/5_lcurve/figures/lcurve.png` and `data/lcurve.csv`: increasing weight produces smoother models at the expense of fit. A red circle, if present, identifies a candidate trade-off weight; a curve without a sharp bend has none and recommends no weight. Grey points are worse in both residual and roughness than another weight. If no corner is found, review the trial range (see [parameters](parameters.md#inv-step-4)). Set `inv.weight`, rerun `swant inv -c my.yaml`, and proceed to resolution tests.

## 5. Test spatial resolution and interpret the model

Read the horizontal spacing in the `grid: ... every ... km` line in `4_inv/log.txt`. Choose cell sizes at least twice that spacing. For example, with spacing no greater than 0.75 km, test two sizes:

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

To test vertical resolution, keep one size and reverse the perturbation sign at a depth within the inverted interval, e.g. `swant checker -c my.yaml --size 3 --flip-depth 0.5`. The tests use the starting model with alternating perturbations (default ±10%), the inversion's paths and settings and noise estimated from its residuals. Check the log for the size, noise and progress; line arrays report each `phase n/4` with iteration detail for the first phase.

Inspect the `5_checker_*` folders in `output` (depth-reversed tests have a `_flip<depth>km` suffix). Compare input and recovered patterns at the plotted depths in `figures/checker.png` and the statistics for all inverted depths in `data/recovery.csv`. Higher correlation indicates better recovery of the pattern's position and sign; slope measures overall amplitude recovery (below one indicates attenuation, above one overshoot). For lines, the table averages four along-line phases at nodes near stations, while the figure shows the unshifted pattern. Inspect the ranges in the log.

The checkerboard shows how one pattern comes back. To see what the value at a node of the final model is an average of, run:

```bash
swant resolution -c my.yaml
```

`data/resolution.csv` in `output/5_resolution` gives, at nodes under the array, the horizontal resolution (km), the horizontal distance from the node to the centre of the averaging kernel (km), the centre and thickness (km) of the depth range averaged and the sum of the averaging kernel; the log summarizes them per depth. In `figures/resolution.png`, (a–f) show the averaging kernels of three depths at the node nearest the array centre (cross; dot in the maps: the centre of the kernel), as maps summed over depth and as sections along the array: a kernel that lies beside or above the cross means that the value there comes from beside or above. Read (g) along a row: how much each true depth layer contributes to the model value at that depth (`data/depth_kernels.csv`; the framed cell is the depth itself; negative: the layer enters with the opposite sign). (h) is the horizontal resolution and the distance from the kernel centre to the node: where the distance is not small against the resolution, the value belongs beside the node. A structure narrower than the horizontal resolution or thinner than the depth range is smeared. Where the centre is shallower than the node, the value there mostly repeats the shallower structure. It takes minutes, growing with the number of travel times and nodes.

Interpret the actual model using these diagnostics together:

- **Coverage:** paths and DWS identify regions with direct sensitivity.
- **Fit:** inspect residuals and `var_reduction_pct` and `robust_sd_final_s` per period; return to the dispersion checks for poorly fitted periods.
- **Velocity bounds:** if nodes reach the model limits, investigate their associated data and the chosen bounds before interpreting their amplitudes.
- **Averaging:** at each depth read the model as an average over the width and depth range of `swant resolution`.
- **Resolution:** compare multiple checkerboard sizes at each depth. A well-recovered pattern supports resolution of features of that scale under the tested geometry and regularization. Check the observed dispersion for directional-noise, higher-mode and phase-cycle errors.

See [methods, sections 7–9](methods.md#7-resolution-test-swant-checker) for the recovery statistics, limits and comparisons against synthetic truth.

## 6. Reruns, exports and troubleshooting

Use this table to find the first step to rerun after changing settings, then run the dependent steps through the required result.

| Changed settings | Rerun from |
|---|---|
| Raw records, station table, channel, response, sampling rate, newly included uncleaned dates or stations | `swant clean` |
| Correlation band outside the response-removal prefilter | `swant clean` |
| Selected dates/stations within already cleaned data, any `cc.*` processing setting (within the removed response band, if applicable) | `swant cc` |
| Velocity range alone, `disp.*` or its reference file | `swant disp` (redraw CC figures to update velocity guides) |
| `inv.vp_vs_ratio` when used by a model reference | `swant disp` |
| Other `inv.*` settings or starting-model input | `swant inv` |
| Checker pattern size, depth reversal, amplitude or noise | `swant checker` |
| Number of nodes of the averaging kernels (`--nodes`) | `swant resolution` |
| `plots.*` | Redraw CC or rerun the corresponding step if figures need updating |
| `cores` | New value applies on subsequent runs |

Clean and CC reuse eligible completed days. Reruns replace step figures and results, append to the log and update `params.yaml`. Save earlier results before comparing settings. Success is marked by `status: finished` and `done in ...`. If a step stops, inspect its log and rerun. Worker exits report a signal or exit code and, during cleaning, the affected station-days. If `dmesg` confirms an out-of-memory kill, reduce `cores` before retrying.

To export stacked correlations as SAC or redraw CC figures in a separate folder, run:

```bash
swant export-sac -c my.yaml -o sac
python -m swant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

See [parameters](parameters.md) for settings and diagnostics, and [methods](methods.md) for the assumptions and limits.
