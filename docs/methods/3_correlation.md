# 3. Cross-correlation and stack (`swant cc`)

[中文](3_correlation.zh.md) | English

**What it does.** The clean records are cut into segments, whitened and correlated pair by pair; the correlations are averaged in sub-stacks of a day or less, and the sub-stacks in one stack per pair. The sub-stacks are kept: they show whether a signal repeats in time and give the error of the velocities.

**How to tell a good result.** In `ccf_sections.png` the arrivals line up between the velocity guides in the band you want to measure; in `ccf_time_*.png` they stay at the same lag through the record; `ccf_spectrum.png` has no narrow peaks far above their surroundings.

## 1. Segments

The records are cut into segments of `cc.segment_s`, overlapping by `cc.overlap` (Welch averaging, Seats et al. 2012). Remove the least-squares line from every gap-free segment. For each station-day, estimate the background standard deviation by the median root mean square (RMS) of the detrended segments with nonzero residuals. This resists slow drift, changes in offset between segments and bursts occupying a minority of segments.

Leave out segments with a gap or zero residual, or whose detrended absolute peak exceeds `cc.max_over_std` × the background scale (peak screening in NoisePy, Jiang & Denolle 2020). The default threshold is 20 times the scale (convention). A record-wide standard deviation can be inflated by bursts, while the median RMS is robust when most windows are undisturbed. Set the threshold to 0 to disable peak screening. Apply a cosine taper over 5 % at each end to the retained residuals.

The log gives, per station, the share of gap-free segments not used (median, largest, stations above 50 %).

## 2. Spectral whitening

Both spectra are whitened (Bensen et al. 2007) before they are multiplied, C_ij(f) = W_i*(f) W_j(f):

```math
W(f) = \frac{F(f)}{\max\left(|F(f)|,\,A(f)\right) + 10^{-30}}
```

A is the centered running mean of |F| over 11 FFT bins (at most the largest odd width fitting the retained band), extending the edge values at the ends. The smoothing width in Hz is about 11/T, where T is the segment length in seconds. NoisePy uses a frequency-domain moving average in points (Jiang & Denolle 2020), and Seats et al. (2012) tested smoothing in frequency bins in their windowed correlations.

Where |F| is above its running mean this is the cross-coherence, F / |F|, which Xu et al. (2021) recommend for high-frequency dense arrays after comparing normalisations. Bins weaker than their local surroundings are divided by the running mean as in the smoothed-spectrum whitening of Bensen et al. (2007), so their random phase receives less weight. A narrow spectral line above the running mean has at most unit weight. In a broad spectral hole the running mean can also be very small, so leakage or rounding noise can still acquire high relative weight.

The band `cc.fmin_hz`–`cc.fmax_hz` is kept, with quarter-octave cosine edges.

## 3. Sub-stacks

The segments whose midpoints fall within each `cc.substack_hours` block of the UTC day are averaged in the frequency domain and transformed to lags −`maxlag`…+`maxlag`. A positive lag means energy travelling from station 1 to station 2 of the pair (names in sorted order).

FFT correlation is circular. After rounding to samples, the segment length N must satisfy N ≥ 2L + 1 for maximum lag L. Otherwise positive and negative lags share samples.

## 4. Stack (`cc.stack_method`)

Each pair uses only segments that pass both stations’ checks.

- `linear`: each sub-stack weighted by its number of joint segments, which gives the mean of all segments (linear stack, Bensen et al. 2007).
- `robust` (default): the same mean with each sub-stack’s count multiplied by a Huber weight (Huber 1981), iterated five times from the median trace; robust stacking of sub-stacks follows Pavlis & Vernon (2010) and was compared for noise correlations by Yang et al. (2023).

A sub-stack’s misfit is √count × its L2 distance from the stack; a misfit above median + 2 × max(1.4826 MAD, 0.25 median) of the pair’s misfits gets the weight (threshold / misfit)². The weight is one number per sub-stack, so the waveform is not altered; when no sub-stack is downweighted the robust stack equals the linear one; with fewer than three nonempty sub-stacks it uses the linear mean, while a day or hour dominated by a passing source counts less.

The weights (count × Huber weight) are stored in `stack.h5` and the jackknife of `swant disp` leaves out each sub-stack with its weight. Pairs with no joint segment have a zero trace and a `count` of 0.

## Narrowband spectral-line detection

The spectrum of the stack is searched for narrow lines (`cc.notch_hz`, `2_cc/figures/ccf_spectrum.png`). Take the median FFT amplitude M(f) across the stacked pairs with data (about 4000 evenly spaced pairs when there are more), with local background B(f) from a running median of M using the smaller of 0.5 Hz and fmin, rounded to bins (at least 9 bins, an even width is increased by one). Within 1.15 × fmin to 0.92 × fmax, initially flag bins where M/B ≥ 4. For the background windows containing any flagged bin, lower B where linear interpolation between the neighbouring unflagged windows gives a smaller background. This prevents a strong line and its shoulders from raising the background used to measure the line.

Recompute M/B, group bins with M/B ≥ 4 separated by at most 0.12 of that width (0.06 Hz for 0.5 Hz; rounded to bins, at least one bin), splitting groups wherever M/B falls below 2 between them, and locate the largest M/B in each group. For each peak, move outward on either side until M/B < 2 (or the spectral edge), taking the larger distance as the suggested stopband half-width h, at least one FFT bin Δf = fs/(2 round(maxlag × fs) + 1) ≈ 1/(2 maxlag). This width criterion is a SWANT heuristic: the excess above background exceeds the broadband level inside the peak's shoulders.

The median spectrum identifies widespread lines across the array. Broadband surface waves do not produce array-wide spikes only one or two bins wide, and the diagnostic alone cannot distinguish an instrumental line from industrial interference or locate individual contributing pairs or dates.

## Optional notches

The user selects the notches. ObsPy's [bandstop](https://docs.obspy.org/packages/autogen/obspy.signal.filter.bandstop.html) and SeisNoise.jl's [filters](https://juliaseismo.github.io/SeisNoise.jl/stable/preprocessing/) likewise take user-selected frequency limits. Bensen et al. (2007, fig. 8) illustrate removing a narrow spectral peak with a notch. In SWANT, the amplitude is set to zero within ±h and restored to one through a raised cosine between h and 1.5h on each side. The phase is preserved, but the removed signal also contains dispersion information.

The FTAN Gaussian amplitude half-gain half-width at centre f is f√(ln 2/α) ([section 5](5_dispersion.md)). For α = 5–75 (the distance table, with 5–50 for wavelength mode) this is 0.372f–0.096f. The zero-gain width as a fraction of the Gaussian full half-gain bandwidth is (h/f)√(α/ln 2); including the transitions the affected width is 1.5 times that fraction. For example, h = 0.02 Hz at 1 Hz removes 5.4–20.8 % of that bandwidth, with 8.1–31.2 % affected including transitions. This motivates narrow stopbands. The log lists the frequency spacing, suggested bands and detected lines outside or wider than the configured stopbands. See [tutorial section 2](../tutorial/2_correlate.md) for the spectral and arrival checks.

## Noise direction

The direction the noise comes from is measured by cross-correlation beamforming (`2_cc/figures/noise_direction.png`, areal arrays; `swant/beam.py`; Ruigrok et al. 2017). With C_ij(f) the spectrum of the stacked correlation of stations i and j at x_i and x_j, the beam power of the slowness vector **p** is

```math
B(\mathbf{p},f) = \mathrm{Re}\sum_{ij} C_{ij}(f)\,\exp\left[i2\pi f\,\mathbf{p}\cdot(\mathbf{x}_j-\mathbf{x}_i)\right]
```

summed over 16 frequencies of each sub-band and all pairs with data. The polar plots show it in dB below the largest value of the band, against the azimuth the waves come **from** and the slowness (radius, s/km). Surface waves form a ring at 1/phase velocity, evenly filled for isotropic noise; power near zero slowness is steep body waves or a signal common to the stations.

The log gives the azimuth and slowness of the largest power; when it is faster than `data.velocity_range_kms` by more than half the width of the main lobe, the log and the panel say that it is not a surface wave, and its azimuth says nothing about the direction of the surface waves. The width of the main lobe is about 1/(f × array aperture), so low frequencies are blurred for a small array, and side lobes depend on the station layout. A line array resolves only the slowness along the line and has no such figure.

## Branches and repeatability in time

For each sub-band the log gives the fractions of pairs whose signal-to-noise ratio reaches `disp.snr_min` on both branches and on only one (the branch-SNR windows of [section 5](5_dispersion.md)). Only pairs at least `disp.min_wavelengths` wavelengths of the fastest velocity at the geometric-mean band frequency long (the signal window clear of zero lag) whose window ends inside the lags are counted.

The figures `2_cc/figures/ccf_time_*.png` show three pairs in the middle frequency band, the stack above the individual sub-stacks against calendar time (blank where the pair has no data). The grey signal windows span the arrivals between the expected fast and slow velocities (dashed lines on the sub-stacks); the blue noise windows begin two periods of the band's low frequency after the slow arrival. The stack drawn is linear, weighted by the valid segment counts; the robust stack in `stack.h5` uses the weights described above.

Phase-weighted stacking in the time–frequency domain (tf-PWS, Schimmel et al. 2011) changes the waveform according to the data. The robust stack uses scalar weights that preserve each sub-stack waveform, and dispersion measurements use the phase of the resulting weighted average.

## Correlations computed elsewhere (`correlations.folder`)

Published data sets often hold correlations, not records. With `correlations.folder`, `swant cc` reads them from SAC files, one per station pair, instead of computing them (`swant/read_correlations.py`); the later steps are the same. The header follows [EarthScope's ANCC product](https://ds.iris.edu/ds/products/ancc/) and NoisePy (Jiang & Denolle 2020): `evla evlo` and `stla stlo` hold the first and the second station, `b` is the lag of the first sample, and positive lags are waves from the first to the second. Parameters: [correlations](../parameters.md#correlations-instead-of-step-1).

**Conventions.** For an outgoing wave exp[−i(kr − ωt)] the correlation C has the far-field phase −(kr − π/4) at positive lags. Files hold C, −C, dC/dt or −dC/dt; the last is the empirical Green's function (Yao et al. 2006). Taken for C, these shift the phase by 180, 90 or −90°: at r wavelengths a velocity error of about 1/(2r) or 1/(4r), 12 % for a quarter of a period at 2 wavelengths. SWANT turns every file into C as `correlations.convention` states: a sign, and for a derivative the division of the spectrum by iω. One-sided files (`b = 0`) are extended first, evenly for ±C and oddly for the derivatives.

**Check against the data** (`swant/phase_convention.py`). The convention is stated by the user and never guessed, but it can be measured, because pairs at many distances separate a constant phase from the velocity: Lin et al. (2008, sect. 4.2) find the phase common to their correlations from triples of stations. SWANT uses the phase-shift method (Park et al. 1998). With φⱼ the phase of pair j at one frequency and H the outgoing wave of [section 5](5_dispersion.md) (H₀⁽²⁾; for Love waves H₀⁽²⁾ − H₂⁽²⁾),

```math
S(c) = \sum_j \exp(i\varphi_j)\,\frac{\mathrm{conj}\left[H(\omega r_j/c)\right]}{|H|}
```

has its largest modulus at the phase velocity, whatever phase the pairs share, and there its phase is that shared phase: 0 for C.

- Pairs 2–7 wavelengths long, at least 20 (7: the farthest offsets recommended by Park 2011); up to 24 frequencies of the correlation band.
- A frequency counts when S is beyond chance (Rayleigh test of the n phases: exp(−nR²) < 0.01 / number of velocities tried, R = |S|/n).
- Its weight is 1/(σ² + 0.1²). Velocity and shared phase are slope and intercept of a straight line, so σ² = −2 ln R · [1 + (mean x / sd x)²]/n with x = kr; the 0.1 rad keep one or two frequencies from deciding alone.
- The data name a convention when the frequencies agree (Rayleigh test, p < 0.01) and their weighted mean is within 22.5° of it. Otherwise the log says that they do not decide.

This is done for the average of the two lag branches, which `swant disp` measures, and, when that does not decide, for half their difference: C is even in the lag and its derivative odd, so a file read with the wrong parity shows there. The log and `2_cc/figures/phase_convention.png` give the phase. Another convention than the stated one gives a WARNING in `swant cc` and again in `swant disp`; the steps go on with the stated one. The check needs a clear fundamental mode: with weak signals, strong lateral variation or few pairs of 2–7 wavelengths it does not decide.

**What is missing.** There are no sub-stacks: no jackknife errors of c and U, `disp.max_jackknife_rel` is left out, and there are no figures over time. Processing before the correlation (whitening, response) cannot be checked. A derivative made by differences keeps the phase but damps high frequencies, sin(ωΔt)/(ωΔt) for central ones, and this stays in C: with little left near half the sampling rate, c moves slightly. Love waves without the RR correlations have no F-J reference ([section 5b](5b_love_waves.md)): `disp.reference` must then be `model` or `file`.
