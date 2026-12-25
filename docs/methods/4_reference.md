# 4. Reference curve (`swant disp`, part 1)

[中文](4_reference.zh.md) | English

**What it does.** A first estimate of the phase velocity of the array, by default picked on a spectrum of all pairs together (the F-J spectrum), tells the measurement of each pair where to look for the arrival and which cycle of the phase is the right one.

**How to tell a good result.** The black curve in `3_disp/figures/fj_reference.png` follows the ridge of the fundamental mode without jumps. This is the most important check of the whole processing: a reference on another mode puts all later measurements on it. How to correct it is in the [tutorial, step 3](../tutorial/3_dispersion.md).

## Where the reference comes from

The reference defines the frequencies eligible for measurement, the group-arrival search window and the phase cycle-count anchor. Measured velocities depend on selected arrivals, which can shift if the reference group velocity is inaccurate. Rising F-J reference velocities trigger a warning because they can indicate erroneous ridge picks. The three reference sources follow common practice in the literature (`disp.reference`):

| Source | What it is | Used by |
|---|---|---|
| `fj` | the F-J spectrum of this array | dense-array studies (Wang et al. 2019; Li et al. 2021) |
| `model` | phase velocities of a 1-D Vs model (`depth_km Vs_km/s`); or of swant inv's 3-D model (`vs_model.csv`), averaged in slowness along each pair's straight path, one reference per pair | Bensen et al. (2007), Lin et al. (2008): predictions of a model; Levshin & Ritzwoller (2001): of a 3-D model along the path |
| `file` | a curve `frequency_Hz c_km/s`, e.g. picked by hand from the F-J figure | the automatic mode of EGFAnalysisTimeFreq (Yao et al. 2006) |

## F-J spectrum

The frequency–Bessel transform is defined as (`disp.fj_method`: `mfj` default, `fj` classic; Wang, Wu & Chen 2019; Xi et al. 2021)

```math
\begin{aligned}
I(\omega,c) &= \int C(r,\omega)\,J_0(\omega r/c)\,r\,\mathrm{d}r && \text{(fj)} \\
I(\omega,c) &= \mathrm{Re}\left[\int \mathrm{conj}\left(C_+(r,\omega)\right) H_0^{(1)}(\omega r/c)\,r\,\mathrm{d}r\right] && \text{(mfj)}
\end{aligned}
```

The spectrum peaks where c is a mode’s phase velocity. By default (`mfj`, Modified F-J; Xi et al. 2021; `CC-FJpy`), SWANT transforms the causal symmetric correlation into cosine + i sine components and integrates with the Hankel function H₀⁽¹⁾ = J₀ + i Y₀, which suppresses crossed artifacts from incoming waves.

In both modes SWANT keeps max(I, 0), the positive main lobes, as Wang et al. (2019) and CC-FJpy show the spectrum: J₀ has negative side lobes, and |I| would turn them into false ridges beside the real ones.

The integral is the trapezoidal rule over the sorted pair distances (double precision), distances rounded to 1 mm and the pairs at one distance averaged first; mfj excludes zero distances (the rule needs distinct distances; a regular array has many equal ones).

## Distance weighting and spatial aliasing

The pairs are those up to `disp.fj_max_distance_km` (default `null`: all). This restricts only the F-J reference spectrum; the subsequent two-station measurements still run on all pairs with data (both pair counts are logged separately). As in CC-FJpy and F-J studies (Wang et al. 2019; Xi et al. 2021), a single distance cap is used across frequencies rather than varying distance by frequency or wavelength. Because the F-J integral weights each pair by distance r, distant pairs carry large weight and offsets beyond where surface waves are visible mainly add noise. The distance limit and frequency band can be assessed from the correlation sections and the F-J spectrum (see [tutorial section 3](../tutorial/3_dispersion.md)).

The spatial sampling condition is k ≤ π/Δr, where Δr is the sampling interval of the pair distances (Wang et al. 2019, eq. 14). The distances of an irregular areal array fill the range densely; those of a line of stations Δx apart are multiples of Δx, so its spectrum is aliased above f = c/(2Δx), and `swant disp` reports the onset of aliasing.

## Automatic picking

At each frequency in `disp.fj_band_hz`, SWANT finds positive local peaks strictly inside `data.velocity_range_kms`. It divides their heights by the tallest candidate height at that frequency. Following the [curve objective in pysismo](https://github.com/bgoutorbe/seismic-noise-tomography/blob/master/pysismo/pscrosscorr.py#L2824), dynamic programming selects the path that maximises ΣA − w Σ(Δc)², where A is normalised height and Δc is the speed change between successive picks in km/s.

A frequency whose candidates would all cost more than they add is left without a pick: near the low end, where the wavelength approaches the length of the array, the fundamental may have no peak in the velocity range, and a pick forced there would pull the frequencies above it onto weak side peaks. With guide points every frequency keeps a pick, since an optional one lets the ridge change to another mode where the fundamental is weak. At the default `disp.fj_smoothness` of 10, a 0.1 km/s step costs 0.1. A row without candidates has no pick and the search restarts after the gap. Set the weight to 0 for independent maxima, discarding any maximum on a scan edge.

## Guide points and reference smoothing

When supplied, `disp.fj_points` take precedence. Each point fixes the nearest positive interior peak in the closest log-frequency row with peaks. Dynamic programming uses guides simultaneously (if two map to the same row the last takes precedence) and chooses the path through the peaks that maximizes the sum of square roots of normalized peak heights minus 10 times the integrated squared slope in log frequency and log velocity. This lets the path follow a weaker ridge between guides. Blank frequency rows contribute no picks. The guided path is found over all measurement frequencies and then clipped to `disp.fj_band_hz`.

All picks receive parabolic sub-grid refinement and robust local linear smoothing against period (rlowess, span 0.3, at least 7 neighbours when available, Cleveland 1979; as its reference implementation, the lowess of R, a pick whose neighbours all lose their weight in the robust refits keeps its own value, and the refits stop when the residuals are at rounding level).

The reference interpolates velocity linearly in ln f between picks, including across missing rows, with no extrapolation. A persistent higher mode or spatial alias can still dominate the picks. See [tutorial section 3](../tutorial/3_dispersion.md) for identifying the fundamental ridge and adjusting guides or the pick band.

At least three F-J picks are required. A file-based reference interpolates ln c against ln f between its endpoints.

Reference group velocity: U = c / (1 − d ln c / d ln f), evaluated with finite differences in log frequency on each continuous run (Bensen et al. 2007, eq. 7).

## Local reference along a line

Where the velocity changes strongly along a line, one curve for the whole array is far enough from the truth of many pairs to put them on a wrong cycle. For `data.array: line` with the F-J reference, each pair therefore gets its own curve (`disp.fj_window_wavelengths`, default 4; `null` keeps one curve):

1. the F-J spectrum is computed in windows moved along the line, from the pairs inside each window. Moving windows are the usual way to follow lateral changes with surface waves (Hayashi & Suzuki 2004; SWIP, Pasquet & Bodet 2017; moving subarrays of a dense noise array, Wang et al. 2020);
2. the window is `fj_window_wavelengths` wavelengths long at every frequency, so it narrows as the frequency rises (frequency-dependent windows, Vignoli et al. 2016). A window with fewer than 30 pairs takes the 30 nearest;
3. in each window one continuous ridge is followed from the array's curve at the lowest frequency, with the picking and smoothing described above;
4. a pair's reference is the phase slowness averaged along its straight path (Woodhouse & Dziewonski 1984).

Only the correlations are used, no velocity model. Areal arrays keep one curve: with a station spacing larger than the short wavelengths, a window of a few wavelengths holds too few pairs.

## Check against the group velocities

The group velocities of the pairs are measured independently of the height of the reference, and they fix the shape of the phase-velocity curve. `swant disp` integrates them and compares the result with the reference (Bensen et al. 2007, eq. 8):

```math
f\,s_c(f) = f_a\,s_c(f_a) + \int_{f_a}^{f} s_u\,\mathrm{d}f'
```

- s_u is the median over the pairs of the measured group slowness at each frequency, s_c the phase slowness of the array. Where each pair has its own reference (lines, 3-D models), the medians are those of the differences from it, so that a change of the pairs measured with frequency does not enter.
- The integration starts at the lowest frequency f_a where at least 10 pairs have both velocities, from the median phase velocity measured there. The waves are longest there and a wrong cycle changes the velocity most. An error of the starting value shrinks in proportion to 1/f.
- The limit is the error of a single pair (half the 16–84 % range of the pairs) carried through the same integral as if it had the same sign at every frequency, which is the upper bound of the propagated error.

`3_disp/figures/reference_check.png` shows both curves with the limit in grey, and the median of the measured phase velocities; the numbers are in `3_disp/data/reference_check.csv`. The cycle count allows for an error of the reference of `disp.reference_error`, and a pair can be off the reference by the difference and the limit together. The log therefore warns where the difference exceeds the limit and the two together exceed `disp.reference_error`; otherwise it only gives the largest difference.

**What it finds.** A reference that is off over part of the band: on another mode, on a side lobe, or bent by scattered picks. On synthetic areal arrays with the reference altered on purpose, the warning came for a jump to the first higher mode and for errors of +10 % and more around one frequency. Errors of −15 % there gave a difference of 8–9 % in the figure and no warning: too slow a reference loses arrivals, so that fewer group velocities are left to test it.

**What it cannot find.** The group velocities say nothing about the starting value: every cycle count gives a curve with the same group velocity ([Boschi et al. 2013](https://doi.org/10.1093/gji/ggs023), section 3.1). A reference far enough off at the lowest frequencies puts the measured phase velocities there on its own wrong cycle, and can then pass. So does a reference that follows a higher mode at all frequencies when the group velocities were measured on that mode too, since they are searched within `disp.group_window` of the reference. The figure of the F-J spectrum remains the main check. No measured value is changed.

## Model reference updates

The reference sets the group-arrival window and cycle count. Repeated 3-D reference updates can pull measurements towards the model and reduce the misfit while reinforcing coherent cycle errors, particularly on lines crossing strong anomalies ([Limits](../limits.md)). A 3-D model from the first inversion is therefore used for at most one new measurement pass; SWANT reports this when reading a 3-D reference. See the [Set or update the reference curve](../howto/reference.md) for the measurement sequence.
