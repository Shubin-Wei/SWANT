# Tutorial: from records to a 3-D model

[中文](tutorial.zh.md) | English

Run each step in order and inspect its results before continuing. In the commands below, `raw` is your waveform folder, `stations.txt` your station table, and `output` the folder for results. Use a new output directory for a new project.

Every step has a folder with `figures/` (quality checks), `data/` (results and inputs to the next step), `log.txt` (progress and warnings), and `params.yaml` (settings, derived values, versions, dependencies and completion status).

## 0. Prepare inputs and configuration

- Continuous vertical-component recordings in any format ObsPy reads (e.g. miniSEED or SAC), in any folder layout.
- A station table (CSV or whitespace separated) with column names, or StationXML. For example:

  ```text
  network station longitude latitude elevation
  XX S001 10.12345 0.12345 0
  ```

  Use the network and station codes in the record headers. The network column is optional. For instruments moved during the survey, add columns `start` and `end` (UTC date or ISO date-time, empty for an open end) and one row per location. A repeated code becomes `XX.S001@1`, `@2`, etc., in time order.
- If known, the expected slowest and fastest Rayleigh **phase** velocities in km/s, estimated from your site's geology or prior measurements (below: without prior velocity measurements).

```bash
lant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 2.5 --cores 2
```

Replace the velocity bounds for your site. Without `--velocity`, init takes 0.15–3.2 km/s, the rule below for a site no softer than stiff soil (NEHRP class D) and no faster than crystalline crust, and says so in the log and in `my.yaml`; the slow bound then makes the first `cc.maxlag_s` and `cc.segment_s` several times longer (e.g. 300 s and 750 s instead of 75 s and 200 s for 0.8 km/s on a 19 km array), so narrow the range after `lant cc` as described below. For a line array set `data.array: line` (or use the init option `--array line`). The default `areal` is for 2-D arrays.

Open `my.yaml` before proceeding.

- **REQUIRED:** confirm input/output paths and velocity range. The example command supplies these.
- **REVIEW:** verify channel and array geometry, dates and instrument response. Supply response metadata for mixed instruments. Check the estimated cleaned data size and target frequency band. If you reduce `clean.fs_hz`, keep every raw rate an integer multiple of it and `cc.fmax_hz` at most 0.4 times it. The suggested upper frequency is a sampling limit. Check `cc.maxlag_s`, `cc.segment_s` and `cc.substack_hours`: jackknife errors require at least three usable sub-stacks per pair.
- **ADVANCED:** keep the processing defaults for a first run. Revisit the reference, inversion band, Vp/Vs and model grid when inspecting subsequent results. `--cores 2` also writes `cores: 2` into the configuration for later steps. Without `--cores`, the file keeps `cores: auto`. Set `cores` to a suitable value for your machine; set `plots.relief: null` for maps without online relief.

### Without prior velocity measurements

Use a geological map to estimate the softest site class within the array. The classical NEHRP classification ([FEMA 450, 2003, §3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)) gives the lower limits of Vs30 (travel-time average shear velocity in the upper 30 m) as 1500, 760, 360 and 180 m/s for classes A (hard rock), B (rock), C (dense soil/soft rock) and D (stiff soil). Multiply the appropriate lower limit by about 0.9 to estimate the slowest Rayleigh phase velocity (1.35, 0.684, 0.324 and 0.162 km/s, respectively). Class E has Vs30 below 180 m/s and no positive lower limit, and class F requires site-specific assessment. Use local shallow velocity information for these sites. The factor 0.9 approximates the Rayleigh/shear speed ratio in a homogeneous elastic half-space (0.9194 at Poisson's ratio 0.25, [Rayleigh equation](https://web.ics.purdue.edu/~nowack/geos557/lecture15b-dir/lecture15b.htm)). Vs30 is only a proxy for velocities at the wavelengths of interest.

For the fast bound, use the shear velocity in crystalline upper crust a few kilometres deep, about 3.3–3.6 km/s, times 0.9 (about 3.0–3.2 km/s). For example, [Brocher (2005), table 1 and eq. 6](https://doi.org/10.1785/0120050077) give Vs = 3.27, 3.40 and 3.53 km/s for Vp = 6.00, 6.25 and 6.50 km/s. His [USGS OFR 2005-1317, eq. 22](https://pubs.usgs.gov/of/2005/1317/of2005-1317.pdf#page=22) uses Vp = 6.20 km/s at 4 km depth in granite. Choose a wider bound if the mapped geology suggests it.

For a synthetic example, consider 50 stations on rock (class B), a median spacing of 0.15 km, a longest path of 10 km, 200 Hz raw sampling and target depths of about 0.05–1 km.

- Start with velocities 0.68–3.2 km/s. The longest path should be at least two wavelengths for phase velocity, giving a low measurement frequency of about 2 × 3.2 / 10 = 0.64 Hz. Allow for the FTAN Gaussian filter and round down as init does: 0.64 × (1 − √(ln 2 / 5)) ≈ 0.402 Hz, hence `cc.fmin_hz: 0.4`.
- As a depth scale use z ≈ λ/3 = c/(3f). The target endpoints suggest frequencies of order 0.68/(3 × 0.05) = 4.53 Hz and 3.2/(3 × 1) = 1.07 Hz. Keep a wider first correlation band of 0.4–10 Hz to allow for uncertainty and filter edges. At 10 Hz the slow-end wavelength is 0.068 km and two wavelengths fit a 0.15 km path. At lower frequencies longer paths are needed. Init reports the approximate depth span of its suggested correlation band as v_slow/(3 fmax) to v_fast/(3 fmin). For the edited band this is 0.023–2.67 km. Depth sensitivity kernels are broad, and the actual usable dispersion band is usually narrower than the correlation band.
- Set `clean.fs_hz: 25` (200/8) and `cc.fmax_hz: 10` (0.4 × 25). With five complete days, the cleaned samples at 200 Hz would occupy 50 × 5 × 86400 × 200 × 4 bytes ≈ 17.28 GB by init's estimate. At 25 Hz they occupy 2.16 GB, one eighth of that amount. Select a few days initially as described below.
- The initial lag suggestion is 10/(0.6 × 0.68) + 4/0.4 ≈ 34.5 s, rounded up to `cc.maxlag_s: 40`; `cc.segment_s: 100` follows from max(2.5 × 40, 10/0.4). Allowing slower velocities lengthens the lag and segment, and extending the frequency band downward (lower `cc.fmin_hz`) also lengthens them. A larger fast bound raises init's suggested low-frequency edge because of the two-wavelength requirement.

Run the cleaning, correlation and dispersion steps below on the initial selection. Read the arrival slopes in `ccf_sections.png` and the velocities of the fundamental ridge in `fj_reference.png` (section 3). Refine `data.velocity_range_kms` and rerun the correlation step to update its figures, then dispersion. The day correlations can be reused if only the velocity range changed. Before raising the lower bound of `data.velocity_range_kms`, inspect the slowest group wavepacket on high-frequency pair figures (`pair_*.png`) so it is not cut out of the signal window. If a shorter lag window or a narrower processing band is warranted, revise `cc.maxlag_s`, `cc.segment_s`, `cc.fmin_hz` and `cc.fmax_hz` as appropriate and rerun correlation and dispersion. Rerun cleaning first if you change `clean.fs_hz`, extend the dates beyond the cleaned days, or extend the band beyond the response-removal prefilter. To narrow the measurement band alone, set `disp.fmin_hz` and `disp.fmax_hz` and rerun dispersion.

During header scanning, the log reports elapsed time and estimates time remaining from the total bytes of files already scanned. The init log shows the selected deployment (the consecutive days with the most station-days), the number of stations with records on each UTC day, the suggested values and the rule for each. The daily counts and sub-stack availability are estimates from record headers, before quality screening. A station with only part of a day of records still counts for that day.

To use N consecutive UTC days, look for a stretch of N days with high daily station counts and edit `data.start_date` and `data.end_date` in `my.yaml`. Both dates are inclusive, so set the end date N − 1 days after the start date. For example, `2026-01-10` through `2026-01-14` selects five days. When cleaning starts, the log recalculates the estimated disk sizes and the number of overlapping pairs with fewer than three groups for the selected dates, sampling rate and configured sub-stack length. Check `cc.substack_hours` against these estimates. After cleaning, check the actual hours in `availability.csv`. For a complete generated configuration see [example.yaml](../examples/example.yaml). [Parameters](parameters.md) explains each field.

## 1. Clean the recordings

```bash
lant clean -c my.yaml
```

Records are matched to the station table, put on a UTC day grid, cleaned and low-pass filtered. Gaps remain gaps. If response metadata is supplied, the instrumental response is removed to ground velocity.

| Inspect in `output/1_clean/` | What to look for and how to respond |
|---|---|
| `figures/stations.png` | All table stations should occupy the expected locations. Red triangles mark stations with cleaned data and open circles mark unused stations. Correct misplaced coordinates and consult the log for unused stations. |
| `data/record_index.csv` | Inspect `start_utc` and `end_utc` for recorder clock errors. The original `start` and `end` columns are Unix seconds. |
| `data/availability.csv`, `log.txt` | Check hours of valid data and station matching. The log lists each unused station, the reason and relevant UTC dates from the record index or the days cleaned. Reasons include records too short to retain valid samples, all gaps, and conflicting overlaps. Each minute the log reports the completed station-days, elapsed time and estimated time remaining. If no station-day finishes, it lists the UTC dates and stations currently being processed. Investigate missing days, wrong clocks, unreadable files or multiple sensors. Adjust dates or exclude persistently bad stations as needed. |

The cleaned daily HDF5 arrays in `data/days/` and `data/stations_used.csv` are the inputs of the correlation step.

## 2. Cross-correlate and stack

```bash
lant cc -c my.yaml
```

Each gap-free segment is detrended and screened by its peak relative to the station-day median segment RMS (default threshold 20). The retained segments are tapered, spectrally whitened and correlated. Sub-stacks preserve temporal information for uncertainty estimates.

| Inspect in `output/2_cc/` | What to look for and how to respond |
|---|---|
| `figures/ccf_sections.png` | In each frequency band, coherent arrivals should move away from zero lag with distance, broadly between the two velocity guides. Note how far they remain visible for the F-J distance limit. Repeated vertical stripes can indicate narrowband interference; check the spectrum and spectral-line warnings. Weak far-offset signal in the high bands is common. |
| `figures/ccf_spectrum.png` | The solid median amplitude curve across pairs with data and the dashed local background show narrow spectral peaks. Red markers locate detected lines and red shading gives the suggested zero-gain stopbands. Check that the peaks are narrow relative to the broadband signal, then copy the suggested `cc.notch_hz` list from the log into the `cc` section as `notch_hz` (or select individual lines) and rerun correlation. With notches, blue hatching marks the applied stopbands and the blue curve shows the median after filtering. Check that the peaks are suppressed and that the spectrum outside the bands and their cosine transitions remains unchanged. Check the arrival moveout again in `ccf_sections.png`. |
| `figures/ccf_time_*.png` | Check the stack, sub-stacks and cumulative SNR for the example pairs. On the stack trace, grey shading marks the signal windows between the arrivals at the fastest and slowest expected velocities on both branches. Blue shading marks the visible late-lag noise windows, starting two periods of the band's lowest frequency after the slowest arrival. The SNR uses the symmetric component and the noise standard deviation from that start (capped at 0.85 × `cc.maxlag_s`) to the full maximum lag. Stable timing and increasing SNR support repeatability. Investigate anomalous days, clock errors or broken sensors before excluding stations or trimming deployment dates. |
| `figures/noise_direction.png` | The roses show median branch SNR by direction of energy travel (sources are on the opposite side). A marked lobe indicates possible directional bias. Missing panels can occur when there are no sufficiently long pairs. |
| `log.txt` | Check counts of stations and pairs, rejected segments and spectral-line warnings. A high rejection rate is a reason to inspect waveforms and station correlations. |

**When to drop days or stations, or change the branch:** lant does not remove whole stations or days because of their correlations; the table shows how to decide from the existing outputs. Drop days with `data.start_date` and `data.end_date` and stations with `data.exclude_stations`; both take effect by rerunning this step, without cleaning again.

| Symptom | Check first | Response |
|---|---|---|
| Many rejected segments at a few stations: the log line `segments not used ... per station` gives the median, the largest station and those above 50 % | The station's hours per day in `1_clean/data/availability.csv` and the correlations involving it | Drop the days if only a few are affected; exclude the station for persistent problems such as clock errors, broken sensors or overlapping records |
| The cumulative SNR of an example pair stops growing when some days are added, or a few sub-stacks have different arrivals (`ccf_time_*.png`) | The station counts and hours of those days in `availability.csv`; the down-weighted fraction on the `robust stack` log line | The robust stack already down-weights outlying sub-stacks. Drop the days if the same days are anomalous on several pairs |
| A marked lobe in a band, with different directions in different bands (`noise_direction.png`, the `noise direction` log lines) | The shares of pairs passing `disp.snr_min` on both branches vs one branch on the `noise direction ... SNR >= ... (disp.snr_min)` log line (same threshold as dispersion QC) | Keep `disp.branch: symmetric`: the symmetric component uses the energy of both branches, and neither branch corrects the directional bias (Methods §8). Use `stronger` only when the weak branch of most pairs has no signal and the symmetric component cannot be measured |
| Very different acceptance of phase and group velocities (`rejections.png` in the next step) | The rejection reasons of each | They are screened separately: group velocities need 3 wavelengths, phase velocities also face the cycle-count and slip checks. `inv.data` uses phase velocities by default |
| No arrival moving out with distance in a band of the sections | The SNR of that band in `ccf_time_*.png` | No need to rerun correlation: the dispersion step rejects them (`snr` and others), and `inv.band_hz` selects the band to invert |

The stack is `data/stack.h5`; `data/days/*.h5` holds the sub-stacks. Changes to the selected dates or excluded stations can be applied at this step using the already cleaned days, provided the requested days and stations are available.

To use the correlations in another program, export SAC files. To redraw correlation figures, specify a separate output folder:

```bash
lant export-sac -c my.yaml -o sac
python -m lant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

## 3. Measure dispersion

```bash
lant disp -c my.yaml
```

The default uses the modified F-J spectrum to construct a reference curve, then measures fundamental-mode phase and group velocities on each pair. Before running, check `2_cc/figures/ccf_sections.png`: `disp.fj_max_distance_km` limits only the pairs entering the F-J spectrum, while the subsequent two-station measurements still use all pairs (so the two pair counts in `log.txt` differ). Because the F-J integral weights each pair by distance r, offsets beyond where surface waves are visible mainly add noise; set `disp.fj_max_distance_km` to the distance where surface waves remain visible in the band where the reference is needed most (if the visible distance is much shorter at high frequencies and blurs the high-frequency ridge, limit `disp.fj_band_hz` or use `disp.reference: model` as described in item 1 below). Keep `disp.branch: symmetric` for the first run. Directional sources may bias either choice of branch.

Inspect in this order in `output/3_disp/`.

1. **`figures/fj_reference.png`** — the black reference must follow a physically plausible fundamental-mode ridge.

   ![Reading the F-J reference spectrum](figures/fj_guide.png)

   - **Recognizing the fundamental mode:** it is the slowest continuous ridge at each frequency; faster ridges above it are higher modes (as at 0.7–2.5 Hz in panel a and 0.7–1.5 Hz in panel b).
   - **When to give `disp.fj_points`:** if the automatic ridge jumps onto a higher mode or drops onto a low-velocity noise lobe (below ~0.7 Hz in the line example part 1 without guides), set `disp.fj_points` to one or more `[frequency_Hz, phase_velocity_km/s]` points on the fundamental ridge. On `fj_reference.png`, each red `+` is linked by a short line to the solid circle marking the peak it snapped to, and `log.txt` prints one line per guide with the snapped frequency row, peak velocity, velocity shift and candidate peak count (e.g. `[0.45, 2.6]` snaps to 2.88 km/s, +0.28 km/s, in the 0.46 Hz row, nearest of 5 peaks). If a guide snaps onto an unintended peak or row, move it onto a clear peak on the fundamental ridge.
   - **When to limit `disp.fj_band_hz`:** if the fundamental ridge fades, blurs at high frequencies or breaks up from spatial aliasing (as above 2 Hz in panel b, where unclipped picks turn upward), restrict `disp.fj_band_hz` to the clear band (e.g. `[0.32, 2.0]`).
   - **When to switch to `disp.reference: model` (or `file`):** if the clear F-J band covers only part of the measurement band, invert that band first and use a saved copy of its 1-D `start_model.csv` as the default model reference (use a copy of the 3-D `vs_model.csv` at most once only when strong lateral variations make the 1-D reference miss some pairs; see below); if a line array is spatially aliased or no continuous fundamental ridge appears, supply a credible external 1-D Vs model (`disp.reference: model`, two columns depth and Vs in km and km/s) or hand-picked curve (`disp.reference: file`, frequency in Hz and phase velocity in km/s) in `disp.reference_file`.
2. **`figures/phase_curves.png`, `figures/group_curves.png`** — expect coherent curves, a plausible median and enough pairs across the intended band. Large or abrupt deviations from the reference can indicate wrong cycle counts. Compare the 16–84% range and `data/median_vs_reference.csv`; deviation beyond the assumed `disp.reference_error` is a warning. Even agreement can conceal wrong cycle counts.
3. **`figures/rejections.png`** — inspect rejection fractions. At each frequency and for each velocity type, the plot counts each pair with a correlation once, under accepted or the first applicable rejection reason in check order (the order of `REASONS` in `lant/dispersion.py`). The fractions therefore sum to 100%, while the log counts every applicable reason and can count a rejected value several times. Short paths commonly limit the low frequencies, poor SNR limits high frequencies, and cycle ambiguity and phase slips (including inconsistent group velocity inferred from phase) limit phase measurements. `tomographic_residual` indicates a phase time that is inconsistent with the smooth dispersion map (methods section 5). Retain the quality thresholds until the cause is understood. Missing or large jackknife errors call for checking the duration and quality of the sub-stacks.
4. **`figures/pair_*.png`** — phase picks should follow a continuous phase crest and group picks a coherent energy ridge. Check the arrival windows against the waveform.

**Rejection reasons of one pair:** `measurements.h5` stores the measurement and a bit mask of rejection reasons for every pair and frequency; `lant.dispersion.reason_names` turns a mask into reason names (empty means accepted). The two station names are in the order of `dispersion.csv`. For example:

```python
import h5py
from lant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.S001", "SY.S012"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

Rejected values are stored as well (nan where nothing was measured). The reasons, in check order:

| Reason | Meaning |
|---|---|
| `no_data` | The pair has no correlation |
| `no_reference` | No reference curve at this frequency (e.g. outside `disp.fj_band_hz`) |
| `path_short` | The path is shorter than `disp.min_wavelengths` (c) or `disp.group_min_wavelengths` (U) wavelengths |
| `no_arrival` | No arrival in the group-velocity window, or an instantaneous frequency too far from the filter centre |
| `snr` | SNR below `disp.snr_min` |
| `cycle_ambiguous` | At the frequency where the cycle count is set, the path exceeds 1/(2 `disp.reference_error`) wavelengths or the group velocity departs from the reference by more than `disp.group_window` |
| `phase_slip` | The phase tracking departs from the prediction by more than `disp.slip_cycles` cycles, or the group velocity implied by the phase velocities disagrees with the measured one |
| `jackknife` | Jackknife error above `disp.max_jackknife_rel` |
| `short_run` | The contiguous run is shorter than `disp.min_points` frequencies |
| `not_longest_run` | The pair has a longer accepted run (one run per pair) |

**How the four band settings relate:**

- `cc.fmin_hz`–`cc.fmax_hz` is the band of whitening and correlation; changing it means rerunning `lant cc`.
- `disp.fmin_hz`–`disp.fmax_hz` sets the measurement frequencies; by default the correlation band narrowed inwards (Methods §5).
- `disp.fj_band_hz` limits only the F-J reference curve, but frequencies without a reference are marked `no_reference` and neither velocity is measured there, so it also limits the measurable band. Each pair's run must lie inside the reference band, and runs shorter than `disp.min_points` are rejected (`short_run`). The cycle count is set by the reference at the lowest frequency of each run (Methods §5, step 6): raising the lower end of `fj_band_hz` raises that start frequency, the path spans more wavelengths, and pairs beyond 1/(2 `disp.reference_error`) wavelengths are rejected (`cycle_ambiguous`).
- `inv.band_hz` only selects which measurements of `dispersion.csv` are inverted; it does not change the measurements and needs no new dispersion run.

**Half-cycle changes between runs:** on a rerun, the log line `against the previous dispersion.csv` gives how many phase velocities accepted in both runs changed their phase travel time by more than half a period, i.e. changed cycle count. These values depend on the reference and at least one of the two runs is wrong; they occur mostly on long paths and where the reference changed most. If the change of reference is justified (a guide point corrected a pick on a higher mode, or a more credible model reference was used), keep the new result. If switching between two equally plausible references moves many values, the cycle counts of those pairs are not determined: increase `disp.reference_error` (a larger assumed reference error accepts only shorter paths) or avoid those frequencies with `inv.band_hz`. Update a 3-D model reference only once (below).

Rerun dispersion after editing the reference settings. `data/dispersion.csv` contains the accepted measurements (one row per pair and frequency, a rejected velocity left empty); `measurements.h5` contains the measurements and rejection flags, and `reference.csv` records the reference.

If the F-J reference only covers a clear subset of the available band, invert those measurements first. To extend the measurement band, save a copy of the resulting model beside the configuration (so the next `lant inv` does not overwrite it) and set:

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

By default, copy the 1-D model `output/4_inv/data/start_model.csv` as `reference_model.csv` (common practice in the literature: updating the reference with the 1-D model from the previous pass, Bensen et al. 2007; Lin et al. 2008). Only when strong lateral variations make the 1-D reference clearly miss some pairs, use a copy of the 3-D model `output/4_inv/data/vs_model.csv` instead, and use it at most once: repeated 3-D model-based reference updates pull accepted measurements towards the model. Use the same material assumptions (including `inv.vp_vs_ratio`) for the reference calculation and inversion. Rerun dispersion with this reference and then invert again.

## 4. Invert the travel times

```bash
lant inv -c my.yaml
```

The default inverts phase travel times. A starting 1-D model is fitted to the median dispersion; the horizontal spacing and depth nodes are derived unless supplied. Choose `inv.band_hz` from the reliable part of the curves. If the shallow ground is known to be dry, consider a physically justified `inv.vp_vs_ratio` before fitting a model (see [Methods §8](methods.md#8-limits)).

| Inspect in `output/4_inv/` | What to look for and how to respond |
|---|---|
| `figures/start_model.png`, `data/start_fit.csv` | Check fit to the median curve and numbers of pairs per period. If the fit is poor, examine the measurement band, assumed material properties and the starting model. |
| `figures/residuals.png`, `data/residuals.csv` | The final model should generally decrease the residual RMS on common data. Check individual periods for persistent misfit and weak coverage. |
| `figures/paths.png` | Check where paths sample the area. For a line array the path and depth-sensitivity panels show where the observations constrain the section. |
| `figures/slices.png`, `figures/sections.png` | Look for coherent structures within coverage (line arrays produce a section). Inspect `data/vs_model.csv`, including the derivative weight sum (DWS); zero DWS identifies nodes without sensitivity. The grid dimensions in the inversion log (latitude × longitude) include a fixed outer ring of nodes. `vs_model.csv` has only the interior horizontal nodes at each depth, so a logged 38 × 38 grid gives 36 × 36 rows per depth. The last depth is the fixed half-space. Confirm resolution in the next step before interpreting details. |

If the model is too rough or overly smooth, run a smoothing-weight sweep:

```bash
lant lcurve -c my.yaml
```

Inspect `output/5_lcurve/figures/lcurve.png`. `lant lcurve` defaults to sweeping 7 weights: `0.02, 0.05, 0.1, 0.2, 0.5, 1, 2` (customizable with `--weights`); total runtime is roughly the number of weights × one `lant inv`. The corner of the trade-off curve (red circle) is a candidate value for `inv.weight` (default 0.15); grey points, whose residual and roughness are both larger than another weight's, did not converge and are left out. Review the corresponding residuals, set the weight and rerun inversion.

## 5. Test spatial resolution

Choose cell sizes at least twice the horizontal grid spacing printed in the inversion log. For example, for a spacing no larger than 0.75 km:

```bash
lant checker -c my.yaml --size 1.5
lant checker -c my.yaml --size 3 --flip-depth 0.5
```

The test uses the starting model with alternating perturbations (default ±10%), the same paths and periods, and noise estimated from the real inversion residuals. The optional depth reversal tests vertical resolution. Run several scales spanning shallow to deep wavelengths appropriate to your target structure.

Inspect the `5_checker_*` folders in `output`. In `figures/checker.png`, compare input and recovered patterns at each depth. In `data/recovery.csv`, correlation describes the pattern match and slope describes the amplitude recovery among nodes with sensitivity (DWS > 0). For a line array, the statistics count only nodes within half a horizontal grid spacing of a station; when stations are denser than the grid, several stations fall beside the same node, so `nodes_with_data` can be much smaller than the station count. Because a single pattern on a line array depends on where anomalies fall relative to stations and noise, `recovery.csv` reports the mean over four along-line phases (0 and 1/2 cell shift, both signs), `log.txt` reports the min–max range per depth, and `model.csv` and `figures/checker.png` show the unshifted pattern. Poor recovery means the feature is weakly resolved at that scale and depth. A successful checkerboard assesses coverage and regularization; directional noise, mode contamination and wrong cycle counts can still bias the actual model.

### Judging the resolved depths and sizes

Read these together; none is enough on its own:

1. **Coverage:** `paths.png` and the DWS in `vs_model.csv`. Nodes with zero DWS have no data. DWS is relative and lant sets no threshold; areas of small DWS usually also fade in the checkerboard recovery, which is the test to rely on.
2. **Fit:** the variance reduction and `robust_sd_final_s` of each period in `residuals.csv`. A period with clearly lower variance reduction and larger remaining spread has travel times inconsistent with each other or with the model; check its dispersion first.
3. **Velocity limits:** the log reports the number of nodes at `inv.vs_min_kms` or `inv.vs_max_kms` when there are any. Those values are clipped and cannot be read as velocities; check the data at those depths before widening the limits.
4. **Checkerboard:** test at least two sizes. Read `recovery.csv` depth by depth: the correlation tells whether position and sign of the anomalies are recovered, the slope how much of their amplitude. A high correlation with a low slope means the position is reliable and the amplitude underestimated. A slope above 1 indicates amplitude overshoot (common at shallow depths, under dense stations or with weak smoothing): position and sign still follow the correlation, while local amplitude may be overestimated—evaluate together with other cell sizes and the L-curve.

In part 2 of the areal example ([Methods §9](methods.md#9-accuracy-on-synthetic-data)), the 2.5 km checkerboard correlation is 0.94–0.98 at 0–0.5 km, 0.84 at 1.5 km and 0.63 at 3 km; the slope falls from 0.82 at the surface to 0.33 at 1.5 km and 0.11 at 3 km. So the positions of 2.5 km anomalies down to 1.5 km can be interpreted, about a third of their amplitude is recovered at 1.5 km, and at 3 km only their rough position shows. The checkerboard tests only the paths and regularization: in the line example the checkerboard correlation is 0.73–0.97, but measurements mixed with a higher mode bring the correlation with the true structure at 0.6–1.5 km down to 0.34–0.39.

## Rerunning and troubleshooting

A completed step records its inputs and settings in `params.yaml`. If an earlier step changes, rerun the dependent steps in order. Clean and correlation steps reuse eligible previously completed days. If a run is stopped, inspect `log.txt` and run it again. If a worker process dies, the log reports its signal or exit code and the UTC day and station(s) being processed during cleaning. A SIGKILL is what the kernel sends when memory runs out: if `dmesg` confirms an out-of-memory kill, reduce `cores` and retry. For other exits, investigate the reported date, station and error before retrying. Use the [parameters](parameters.md) and [methods](methods.md) pages to understand the quality thresholds and the assumptions behind the results.
