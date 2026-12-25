# 5. Two-station phase and group velocities (`swant disp`, part 2)

[中文](5_dispersion.zh.md) | English

**What it does.** For every pair and frequency the arrival of the surface wave is found, isolated and its phase read: the arrival time of the wave packet gives the group velocity U, the phase gives the phase velocity c. Values that do not pass the quality control are kept in `measurements.h5` with the reason, and left out of `dispersion.csv`.

**How to tell a good result.** The curves in `phase_curves.png` and `group_curves.png` form one coherent bundle around a plausible median, without groups of curves shifted by a constant step (which are errors of the cycle count), and enough pairs are left at the frequencies you want to invert (lower panels, `rejections.png`).

## Frequencies

By default the measurement band runs from cc.fmin_hz / (1 − √(ln 2/5)) to cc.fmax_hz / (1 + √(ln 2/5)), rounded inward to grid frequencies.

The steps below are done for each pair and each measurement frequency f of the 1-2-5 grid: in each segment 1–2, 2–5, 5–10 × 10^k Hz, steps of a tenth of its lower end, i.e. 1.0, 1.1, … 1.9, 2.0, 2.2, … 4.8, 5.0, 5.5, … 9.5, 10 Hz; neighbours 4–10 % apart, about the constant relative spacing of the log-spaced grids of AFTAN and EGFAnalysisTimeFreq, in round numbers.

## Step 1. One-sided signal (`disp.branch`)

The default is the symmetric component, the mean of the positive and time-reversed negative lags (Bensen et al. 2007). With `stronger`, the higher-SNR branch of each pair is chosen once on the stack and reused for delete-one-group stacks. Branch SNR is peak absolute amplitude between expected arrivals (using the velocity range) divided by the RMS after the window (see `branch_snr`). `measurements.h5` records side 0, 1 or −1.

Oblique incident noise at angle θ to the path can cause an apparent speed-up by 1/cos θ (Tsai 2009).

## Step 2. Narrow-band filters (`disp.alpha_mode`)

The filters are Gaussian, G(f′) = exp[−α ((f′ − f)/f)²] (constant relative width, FTAN; Levshin & Ritzwoller 2001).

With `disp.alpha_mode: distance`, α follows the pair distance as EGFAnalysisTimeFreq takes it (Yao et al. 2006): 5 at 0 km, 8 at 100 km, 12 at 250 km, 20 at 500 km, 25 at 1000 km, 35 at 2000 km, 50 at 4000 km, 75 at 20000 km, linearly interpolated and held at the endpoints.

With the default `disp.alpha_mode: wavelength`, α = clip(max(α_dist, 5 √(max(N_λ, 3)/3)), 5, 50), where N_λ = r f / c_ref, so short paths keep filters wide enough to avoid zero-lag leakage and paths of many wavelengths use narrower ones.

The basis is the filter width of the best time resolution (Inston et al. 1971; Cara 1973): where the arrival time varies about linearly with frequency, the filtered wave packet is shortest at α = π N_λ (c/U) |d ln U / d ln f|, proportional to N_λ. On the reference curves of four synthetic data sets the median of α/N_λ is 1.8–2.0; the second pass uses 5/3, and the first, before other waves are suppressed, the square root, between a constant and the proportional width.

## Step 3. Group arrival, signal-to-noise ratio and group velocity

**Group arrival** t_g: at each frequency, the interior envelope maxima (at most six, the largest) between r/((1+w)U_ref) and r/(max(0.5, 1−2w)U_ref), w = `disp.group_window` (default 0.3; the window reaches further on the slow side, where a basin puts the arrival); dynamic programming then follows one continuous arrival ridge over the frequencies, as AFTAN and pysismo follow a ridge instead of taking each maximum alone: it maximises the normalised envelope heights minus 10 Σ(Δln U)², a further 4 Σ(Δln U)² for steps to faster velocities, and 2 max(|U/U_ref − 1| − w, 0)² beyond ±w of the reference.

Peaks beyond ±w must reach at least 25 % of the strongest candidate. The search uses interior peaks within the available lag samples; the default velocity corridor is 0.5–1.3 times U_ref.

**SNR**: the envelope at the peak sample divided by the RMS of the real filtered signal from two periods after max(r/((1−w)U_ref), t_g) to the end of the untapered lag window (using at least its last 15 %), leaving out the final taper (one second or half the branch, whichever is shorter), where the filters' input is tapered.

**Group velocity** U = r / t_g. The arrival time belongs to the instantaneous frequency of the filtered signal at t_g (sub-sample linear interpolation of the two one-sample phase steps around t_g, as AFTAN's `fmax` computes it, unambiguous up to the Nyquist frequency, and required to satisfy |f_inst/f − 1| ≤ min(0.5, √(2/α))), not to the centre of the filter (Levshin et al. 1972; Bensen et al. 2007); within each run of consecutive arrivals the group times are interpolated (in ln f) from the instantaneous frequencies back onto the measurement frequencies of that run, never across a gap; a frequency whose own arrival failed (SNR, or no arrival) stays rejected.

**Second pass.** With `disp.phase_match_isolate: true` (default; two-pass AFTAN, Levshin & Ritzwoller 2001), each usable run is phase-equalized using the pass-1 group-time curve (with a flat-top spectral window extending beyond the run by f_edge √(0.5/α_edge) at each edge), isolated in the time domain around the collapsed pulse peak with a scale-invariant `tgauss` window (AFTAN, its window factor `fmatch` at the default of 1) to suppress interfering higher modes and coda, and re-measured on the isolated waveform for both U and c. In `wavelength` mode the isolated waveform uses α = clip(max(α_dist, 5 max(N_λ, 3)/3), 5, 50) for group arrivals, phase matching and jackknife estimates. If the second pass finds no valid peak, the first arrival and instantaneous frequency stand. SNR always comes from the first pass.

## Step 4. Phase-matched filter

The filter is that of Herrin & Goforth (1977) and FTAN: the spectrum (of the isolated waveform when `phase_match_isolate` is enabled) is multiplied by exp(iΨ), Ψ(ω) = ∫ t_g dω, which removes the dispersion of the arrival. The phase Φ(f) is the argument of the Gaussian-weighted sum of F(f′) exp(i[Ψ(2πf′) − Ψ(2πf)]).

Reading the phase of the narrow-band signal at t_g instead is biased when the group delay changes inside the filter band. t_g here and in step 6 is the group-time curve of step 3, at the instantaneous frequencies, as AFTAN builds the filter from the measured group-velocity curve: where the dispersion is steep, the envelope maxima at the filter centres are off by up to a period, and a Ψ built from them turns the phase by up to half a cycle, enough for the cycle count to slip.

Beyond the ends of the measured run the group times go on with the shape of the reference group velocity, joined to the end values: the Gaussian filters near the ends reach these frequencies, and with constant times there the dispersion left in the pulse made c too slow at 2–3 wavelengths (by 1.4–1.9 % on the layered model of the examples with the fundamental alone and no noise; 0.1–0.6 % with the reference's shape).

## Step 5. Phase travel time

```math
t_p = -\frac{\Phi-\pi/4}{2\pi f} + \frac{N}{f}, \qquad c = \frac{r}{t_p}
```

where π/4 is the far-field phase of J₀ (Lin et al. 2008) and N is the cycle count, followed by exact finite-distance Hankel phase correction using H₀⁽²⁾(kr) (removes the ~0.08 % far-field bias at 2 wavelengths and vanishes as (kr)⁻²). r is the distance on the WGS84 ellipsoid (Vincenty 1975).

## Step 6. Cycle count

A usable run is cut to the range of its group times interpolated onto the measurement grid (and one beyond each end): beyond them the group delay of the phase-matched filter would be held constant. A run with fewer than two such group times is not measured (reason `no_arrival`): the uninterpolated arrival times at the filter centres are off by up to a period where the dispersion is steep (step 4), enough for the cycle count to slip.

At the lowest frequency of the run, N is chosen to bring t_p closest to r/c_ref. Neighbouring values of N differ by one period in travel time, corresponding to a first-order relative velocity difference λ/r. The cycle is determined by the reference under the half-cycle error condition, approximately **a path length of at most 1/(2e) wavelengths** (`disp.reference_error`, default 0.1, i.e. 5 wavelengths). This bound is first order in e: for a true velocity e slower than the reference the count shifts by n e / (1 − e) on a path of n reference wavelengths, half a cycle at (1 − e)/(2e) wavelengths (4.5). SWANT uses the first-order bound 1/(2e).

Runs that start on longer paths are not measured (reason `cycle_ambiguous`), nor runs whose group velocity at that frequency is outside ±`disp.group_window` of the reference: there the reference is too far off for the count (their U retains its own QC).

The measured group delay predicts the next phase travel time (AFTAN), then the nearest cycle is selected:

```math
\omega_k\,t_{\mathrm{pred},k} = \omega_{k-1}\,t_{k-1} + \frac{1}{2}\left(t_{g,k}+t_{g,k-1}\right)\left(\omega_k-\omega_{k-1}\right)
```

on a grid four times denser than the measurement grid; a difference from the predicted time of more than `disp.slip_cycles` cycles (default 0.3) ends the run.

A slip that this check misses bends the curve: in each surviving phase run of at least three frequencies, compute U_implied = c / (1 − d ln c / d ln f) (Bensen et al. 2007, eq. 7). Reject phase values from the first frequency where |U_implied/U − 1| > 0.3 through the end of that run, using the computed U even when its own QC rejects it; missing U skips the check (reason `phase_slip`; the same consistency check as in ftan-ambient-noise-picking).

**The premise of the cycle count.** At the frequency where N is assigned, the reference should be close to the pair's true velocity. SWANT cannot check this directly. A 16–84 % phase-velocity band far from the reference is a warning (see `phase_curves.png`), but incorrect cycle counts can fold genuine differences back towards the reference. A strong localized anomaly may affect few pairs. Raising the lower reference frequency can raise the anchoring frequency and increase path length in wavelengths, causing rejection by the 1/(2e) condition. When a previous dispersion.csv exists, the cross-run diagnostic counts commonly accepted phase travel times with |r / c_new − r / c_old| f > 1/2, indicating sensitivity to cycle selection. See [tutorial section 3](../tutorial/3_dispersion.md) for interpreting this comparison.

## Step 7. Error

The error is a delete-one-group jackknife over the sub-stacks of `swant cc` (each sub-stack left out in turn; Efron & Stein 1981): σ² = (g−1)/g Σ (c_i − c̄)² when the sub-stacks carry equal weight, and the same for U.

Sub-stacks of unequal weight (days of different length, robust stack weights) use the unequal-group form of Busing et al. (1999): with p_i the share of the stack weight in the sub-stack left out and h_i = 1/p_i, the pseudovalues q_i = h_i c − (h_i − 1) c_i, their mean c_J = Σ p_i q_i, and σ² = (1/g) Σ (q_i − c_J)² / (h_i − 1); the velocity reported is still that of the full stack.

Only nonzero-weight groups with data remaining after deletion enter the estimate; at least three are required. Phase jackknife values are aligned to the full-stack cycle; group jackknife arrivals are searched in a symmetric ±w window around the full-stack arrival velocity (reference U when no full-stack arrival exists). It measures the repeatability over time only: not the errors of the reference, of the cycle count or of uneven noise.

## Step 8. Quality control

All thresholds are in `disp`. They are applied to c and U separately (the cycle count and the phase tracking concern c only):

| Criterion | Default | Basis |
|---|---|---|
| SNR ≥ `snr_min` | 10 | Bensen et al. (2007) and Lin et al. (2008) use 10; EGFAnalysisTimeFreq 5. On synthetic lines, where every pair has a local reference ([section 4](4_reference.md)), 5 accepts about 1.7 times as many values without more cycle errors; on areal arrays it raises the cycle errors (1.2 against 0.3 %) |
| path ≥ `min_wavelengths` × λ for c, `group_min_wavelengths` × λ for U (c: λ = c_ref/f before the measurement, then again with the measured c; U: λ = c_ref/f) | 2 / 3 | far-field approximation: Bensen et al. (2007) require 3 for group velocities; Luo et al. (2015) show that 1–2 wavelengths suffice for phase velocities |
| σ ≤ `max_jackknife_rel` × c (or × U) | 2 % | convention; `null` switches it off. For c the run ends at the first frequency that fails it: the tracked cycle count is not carried across a value that does not repeat over time |
| one run of at least `min_points` frequencies | 6 | longest passing segment per pair and velocity kind, breaking ties by mean SNR; length a convention |

## Spatial consistency (phase only)

With `disp.tomographic_qc: true` (default), fit an overly smooth dispersion map at each frequency to the initially accepted phase travel times, then reject measurements whose travel-time residual departs from the median residual at that frequency by more than three standard deviations (Bensen et al. 2008; Moschetti et al. 2007; reason `tomographic_residual`). The standard deviation is the robust 1.4826 × median absolute deviation, as in the tomography QC of surfpy (`raytomo/tomorun.py`): Bensen et al. (2008) use the RMS, which the outliers themselves inflate (on the synthetic sets of [section 9](9_accuracy.md) the RMS form left about twice as many values off by half a cycle).

SWANT fits slowness on a coarse grid in local planar coordinates whose spacing is the larger of twice the median nearest-neighbour station spacing and the wavelength of the median measured phase velocity at that frequency. Bilinear slowness is integrated along straight paths. Skip the check with fewer than ten paths or as many active grid vertices as paths. Retain the longest passing segment per pair again. A real localized anomaly can also leave a large residual, and spatially coherent cycle errors may survive this check.

## Uneven noise sources (phase only)

With `disp.direction_correction: true` (default `false`; areal arrays; `swant/noise_direction.py`), SWANT estimates the azimuthal distribution of the noise energy from the correlations and takes the bias it causes off c, before the spatial consistency check, after Yao & van der Hilst (2009) and Wang et al. (2016). Noise of distant sources crosses the array as plane waves; with E(θ) their energy against the azimuth θ they come from, the correlation of two stations r apart, the second at azimuth φ from the first, has the spectrum

```math
C(f)=\frac{1}{2\pi}\int_0^{2\pi}E(\theta)\,e^{\,i k r\cos(\theta-\varphi)}\,\mathrm{d}\theta, \qquad k=2\pi f/c
```

Even energy gives J₀(kr). Where E varies slowly, the relative change of c is E″/(2E(kr)²) at the azimuth of the path (Weaver et al. 2009; Froment et al. 2010; for the symmetric component, E(φ) + E(φ + 180°) in place of E): paths along a maximum of the noise come out slow, paths beside it fast, less so the longer the path. Beside a sharp source this expansion fails, and SWANT evaluates the integral itself.

1. **Energy**: at each frequency, E at 4° steps (linear in between) from the real and imaginary parts of the spectra of the accepted pairs that also pass the spatial consistency check, by linear least squares with a first-difference smoothing (Yao & van der Hilst 2009, eq. 17) and E ≥ 0; the weight of the smoothing is set by generalised cross-validation (Golub et al. 1979). k comes from a smooth velocity map of all accepted values at that frequency (straight rays, grid spacing the larger of the median station spacing and one wavelength): with each pair's own c the bias would be explained by energy along the path. A frequency needs at least 90 accepted pairs, as many as there are azimuths; at the others E is interpolated in ln f.
2. **Bias**: SWANT's own measurement (steps 1–6 above) of the synthetic correlation of E on each path, divided by that of even energy, minus 1.
3. **Correction**: c is divided by 1 + bias; steps 1 to 3 are done twice.

Values are rejected (reason `source_direction`) where the synthetic correlation gives no velocity, or where the phases for E and for even energy differ by a quarter of a cycle or more: the direct wave between the stations then no longer leads the arrival. Whitened records have the same power at every station whatever their gain, distance to the sources and attenuation on the way, so all correlations share one scale, which cancels in the bias. Local noise and the attenuation between the two stations still weaken single correlations; they do not follow the azimuth of the path and enter the least squares as misfit. `measurements.h5` stores the bias taken off (`direction_bias`) and E (`noise_energy`, against `noise_azimuth_deg`). Group velocities are not corrected.

On synthetic plane-wave correlations of 100 stations over a medium with lateral structure and two modes, the median bias over 15° of path azimuth was at most 0.04 % for energy varying smoothly by a factor of about 4.5 (0.4 % on paths of 2–3 wavelengths), and 6.0 % with 80 % of the energy from a 45° sector; the correction left 0.03 % (0.12 %) and 1.4 %, and reduced the values off by half a cycle or more in the second case from 4.3 to 2.3 %. With even energy it changed nothing (median error 0.19 % in both). On correlations made by `swant cc` from simulated records (80 % of the sources in a 45° sector, the others all around the array, layered medium) the energy peaked in that sector but only at 2–4 times its mean, the bias was small to begin with, and the median error of c was about 0.33 % with and without the correction: it matters when nearly all of the energy comes from one or two sectors. It multiplies the time of `swant disp` by about two to five.

## First higher mode (phase only)

With `disp.higher_mode_model` (default `null`; `wave: rayleigh`; `swant/higher_mode.py`) set to a copy of the 3-D model of a first `swant inv`, SWANT takes the bias caused by the first higher mode off c before the spatial consistency check. Where the higher mode has nearly the group velocity of the fundamental mode, both arrive together, no filter separates them, and the measured phase is that of their sum. Gee & Jordan (1992; described by [Gaherty 2004](https://doi.org/10.1111/j.1365-246X.2004.02371.x), section 2) apply the same filters to the data and to a synthetic seismogram that contains the interfering waves, and subtract the two phases. Here the synthetic is the correlation of two modes in even noise,

```math
C(f)=\frac{J_0(k_0 r)+q\,J_0(k_1 r)}{1+q}, \qquad k_i=2\pi f/c_i
```

with q the strength of the higher over the fundamental mode.

1. **Velocities**: c₀ and c₁ of every column of the model (the root search of the inversion's forward calculation, continued to the next root), their slowness averaged along the straight path of each pair.
2. **Levels**: the model was inverted from biased velocities, so its c₀ is off where the correction matters most. At each frequency one factor on the c₀ of all pairs, one on their c₁ and the two strengths are fitted to the correlation spectra of all pairs longer than one wavelength. The higher mode is followed in frequency from where it improves the fit most; it ends where the model does not have it, or where the Bayesian information criterion (Schwarz 1978) no longer prefers it. SWANT found no published precedent for this step.
3. **Bias**: the synthetic of each pair goes through the filters of the pair's own measurement; its phase time less r/c₀ is subtracted from the measured one. This is done twice, the second time with the corrected c of the pair in place of c₀. Only frequencies where step 2 finds the higher mode are corrected.

A value is left as it was where the corrected c differs from the levelled model by a quarter of a cycle or more along the path, and so are all values of a frequency where this happens on more than 18 % of the paths: with phase errors that large the subtraction no longer reduces the mean square error (derivation in `swant/higher_mode.py`). The log gives their number and warns of these frequencies. `measurements.h5` stores what was subtracted (`mode_delay`, in seconds; NaN: not corrected) and q (`mode_strength`). A 1-D model is refused, and so is the combination with `disp.direction_correction`.

Results on synthetic correlations with two modes, each corrected with the model of its own first inversion:

| Data | Frequencies | Median error of c, before → after |
|---|---|---|
| Line, higher mode of varying strength along the line | 0.80 / 0.90 / 1.00 / 1.10 Hz | −1.3 / −2.5 / −3.0 / −1.9 % → −0.2 / −0.6 / −0.7 / −0.6 % |
| Areal array, median of the absolute error | 0.7–1.5 Hz | 0.70 % → 0.40 % |

No additional value is half a cycle or more off. On the line, values at the lower edge of the corrected band (0.70 Hz) scatter more than before (68 % within 1.8 instead of 1.3 %). With models 5 % too fast or too slow, or with their anomalies halved or removed, the bias at 0.8–1.5 Hz was reduced or the values were left unchanged. The effect on the inverted model is mixed ([section 8](8_limits.md)).

## Steep ground (`data.topography`)

A surface wave follows the ground where the ground is smooth at the scale of the wavelength. With an elevation grid in `data.topography`, distances are measured along the ground, for every pair and frequency (`swant/topography.py`). As Hao et al. (2024) and their program SurfATT do, the elevation h is first smoothed with a Gaussian of the standard deviation 2.5 λ/(2π), λ the wavelength of the reference curve; the factor 2.5 comes from the simulations of Köhler et al. (2012). A step (dx, dy) on the map then has the length

```math
ds^2 = dx^2 + dy^2 + \left(\frac{\partial h}{\partial x}dx + \frac{\partial h}{\partial y}dy\right)^2
```

The phase time is the integral of ds/c. The group time is the derivative of the phase with respect to the angular frequency, and because the smoothing changes with the frequency it has a second term. With M the integrand of the lengthening, ∂h/∂xᵢ ∂h/∂xⱼ, the group time is the integral of 1/U over the lengths computed with M − dM/d ln λ, derived here for small slopes; the group velocity itself does not enter.

`swant disp` uses these lengths along the straight path in the F-J spectrum and for c and U; `dispersion.csv` gains the columns `stretch_c` and `stretch_u`, length on the ground over `dist_km`. `swant inv` and `swant maps` trace the rays over the ground: the eikonal equation on the map then becomes elliptically anisotropic, |∇T|² − (∇h·∇T)²/(1 + |∇h|²) = 1/c², and is solved by fast marching with the direction of ∇T from a first march (`swant/inversion/dsurf_terrain.py`). On an inclined plane, and against shortest paths found by direct minimisation on rough ground with rms slopes up to 0.2, the times are as accurate as on level ground (largest error 0.4–0.7 % with nodes 1 km apart).

On synthetic correlations of 49 stations in mountains (rms slope 0.3) above a layered model:

| | Phase velocity, median error | Group velocity, median error |
|---|---|---|
| distances on the map | −1.5 % | −2.1 % |
| distances on the ground | −0.01 % | +0.3 % |
| the same model under level ground | −0.1 % | +0.1 % |

The inverted Vs with the ground distances is, in the median at every depth, within 0.1 % of that of the level array; with map distances it was up to 2.9 % lower above 0.7 km, and its scatter below the stations up to four times larger. The log names the frequencies at which the correction cannot be trusted; the condition and what is left out are in [Limits](8_limits.md#topography).

The grid is a NetCDF file as GMT writes it, for example `gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc`. It must hold all stations and should reach two of the longest wavelengths beyond them.

## Rejected values

Every rejected value keeps its reasons (bit masks `reason` and `reason_u` in `measurements.h5`; names in `swant.dispersion.REASONS`). `median_vs_reference.csv` compares median accepted velocities with the reference. Large or abrupt departures warrant checking the reference and cycle tracking; a small deviation alone is insufficient evidence of accuracy.

## Accuracy on exact correlations

On exact correlations (J₀ spectra of a dispersive medium, `tests/test_measurement.py`, SNR threshold 5, jackknife QC disabled, default adaptive filtering): c within 0.4 % (95 %) beyond 5 wavelengths and 1.5 % at 3–5 wavelengths; U within 1 % (95 %), with absolute median bias below 0.7 % in the test (filter bandwidth affects the envelope peak).

Love waves are measured in the same way on the transverse component; what differs is in [5b. Love waves](5b_love_waves.md).
