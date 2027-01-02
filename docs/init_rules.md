# How `swant init` chooses its suggestions

[中文](init_rules.zh.md) | English

`swant init` reads the headers of the records and the station table and suggests the settings that depend on the array. This page gives the rules, so that you can judge a suggestion and change it on good grounds. The rule used is also written next to each value on the terminal.

## Velocity range

Use a geological map to estimate the softest site class within the array. The classical NEHRP classification ([FEMA 450, 2003, §3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)) gives the lower limits of Vs30 (travel-time average shear velocity in the upper 30 m) as 1500, 760, 360 and 180 m/s for classes A (hard rock), B (rock), C (dense soil/soft rock) and D (stiff soil). Multiply the appropriate lower limit by about 0.9 to estimate the slowest Rayleigh phase velocity (1.35, 0.684, 0.324 and 0.162 km/s, respectively). Class E has Vs30 below 180 m/s and no positive lower limit, and class F requires site-specific assessment. Use local shallow velocity information for these sites. The factor 0.9 approximates the Rayleigh/shear speed ratio in a homogeneous elastic half-space (0.9194 at Poisson's ratio 0.25, [Rayleigh equation](https://web.ics.purdue.edu/~nowack/geos557/lecture15b-dir/lecture15b.htm)). Vs30 is only a proxy for velocities at the wavelengths of interest.

For the fast bound, use the shear velocity in crystalline upper crust a few kilometres deep, about 3.3–3.6 km/s, times 0.9 (about 3.0–3.2 km/s). For example, [Brocher (2005), table 1 and eq. 6](https://doi.org/10.1785/0120050077) give Vs = 3.27, 3.40 and 3.53 km/s for Vp = 6.00, 6.25 and 6.50 km/s. His [USGS OFR 2005-1317, eq. 22](https://pubs.usgs.gov/of/2005/1317/of2005-1317.pdf#page=22) uses Vp = 6.20 km/s at 4 km depth in granite. Choose a wider bound if the mapped geology suggests it.

For an array on soft ground a few kilometres wide or less, always give the velocities: from the default range init would suggest frequencies far above those of the surface waves. If the ridge of the F-J spectrum reaches the edge of the range later, widen `data.velocity_range_kms` before anything else.

For a longest pair above 100 km init takes 2.5–4.5 km/s instead: such arrays measure waves of 50 km and more, which sense the whole crust and the upper mantle, and a slow end of 0.15 km/s would give correlation lags of hours. The 100 km is a convention.

Init otherwise defaults to 0.15–3.2 km/s (using approximate bounds from the class D Vs30 lower limit and crystalline upper-crust Vs of about 3.5 km/s, each multiplied by 0.9). The slow end can increase the first correlation lag, segment length and storage. Refine the range after the first dispersion pass using the correlations against distance, the F-J spectrum and the measurements of single pairs, retaining slow group arrivals and the late-lag noise window.

For Love waves (`--wave love`) init takes the same shear velocities without the factor 0.9: 0.15–3.5 km/s, and 2.5–4.8 km/s for a longest pair above 100 km. A Love wave travels at a velocity between the lowest shear velocity of the layers and that of the ground below them.

## Dates

Init selects the run of consecutive UTC dates with the most station-days, counting only days on which at least two stations recorded. The run may begin and end with days of few stations: see the daily counts. The daily counts use the matched stations in that deployment as the denominator and include partial days, estimated from record headers. Check actual valid hours after cleaning. The header-scan remaining time is estimated from the total bytes of scanned files. In `record_index.csv`, `start` and `end` are Unix seconds, with additional UTC string columns. To select N days, edit the dates above; the end is N−1 days after the start (e.g. 2026-01-10 through 2026-01-14 is five days). The selection is a continuous interval.

## Sampling rate

The suggested sampling rate is the lowest whole-number rate, reachable from each raw rate by integer decimation, with 0.4 × it at or above 2 v_fast / (median spacing) × (1 + √(ln 2 / 5)): the frequency at which neighbouring stations are two wavelengths apart even at the fastest velocity, the condition that also gives `cc.fmin_hz` from the longest pair. Above it no further pair joins the measurements. It is the highest such rate when none reaches that frequency. Raise it for shallower targets if the correlations stay coherent there.

For a line array the frequency is v_fast / (2 × median spacing) × (1 + √(ln 2 / 5)) instead: above it the F-J spectrum of a line, from which the reference curve comes, is spatially aliased (Wang et al. 2019, eq. 14).

If no such rate exists, init uses the lowest raw rate if every rate is a whole multiple of it; otherwise init stops (organize or resample the input first). Clean reports incompatible station rates before reading any day. Estimated cleaned-array size is station-days × 86400 × fs × 4 bytes.

## Band, lag, segment and sub-stack length

- Low band edge: a path r_max spanning two wavelengths at the fast velocity v_fast gives f = 2 v_fast / r_max (two-station far field, Bensen et al. 2007; Luo et al. 2015). Allow for Gaussian half-gain width by multiplying by 1 − √(ln 2/5) and round down to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k Hz (the round numbers of inversion frequencies). For a longest pair above 100 km the measurements start at 150 s or shorter periods, the range in which regional networks record ambient noise (Bensen et al. 2007: 7–150 s).
- Keep the long periods even if you only want maps of short ones: they fix the number of cycles of the long paths. After raising `cc.fmin_hz` or `disp.fmin_hz`, pairs longer than 1 / (2 `disp.reference_error`) wavelengths at the longest period measured, 5 by default, can be lost. Use `inv.band_hz` to limit the inversion.
- High band edge: 0.4 × the suggested sampling rate, rounded down to three significant digits (anti-alias low-pass at 0.8 × Nyquist). Adjust band and sampling rate using the signal-to-noise ratio, rejection fractions and target band.
- Lag and segment: the suggested lag is r_max / (0.6 v_slow) + 4 / fmin (0.6 is an empirical margin for slow group velocity and four periods allow for the late-lag noise window); the segment is max(2.5 maxlag, 10 / fmin). Both round up to the same round-number sequence.
- Sub-stacks: suggest 24 h if the median overlapping pair recorded together for at least three days; otherwise suggest the longest length estimated to give that pair three groups (minimum 1 h). If no pair has an estimated three hours of overlap, init stops. The log estimates insufficient pairs and storage for each length. Shorter lengths retain shorter overlaps, longer lengths save storage.

With default jackknife QC, dispersion stops if the total number of sub-stacks is below three; for individual pairs with insufficient coverage the uncertainty cannot be estimated. Increase the coverage or shorten `cc.substack_hours` and rerun cc. Setting `disp.max_jackknife_rel: null` disables this uncertainty criterion; pairs with fewer than three usable groups still have no repeatability estimate.

## Worked example

For a synthetic example, consider 50 stations on rock (class B), a median spacing of 0.15 km, a longest path of 10 km, 200 Hz raw sampling and target depths of about 0.05–1 km.

- Start with velocities 0.68–3.2 km/s. The longest path should be at least two wavelengths for phase velocity, giving a low measurement frequency of about 2 × 3.2 / 10 = 0.64 Hz. Allow for the FTAN Gaussian filter and round down as init does: 0.64 × (1 − √(ln 2 / 5)) ≈ 0.402 Hz, hence `cc.fmin_hz: 0.4`.
- As a depth scale use z ≈ λ/3 = c/(3f). The target endpoints suggest frequencies of order 0.68/(3 × 0.05) = 4.53 Hz and 3.2/(3 × 1) = 1.07 Hz. Keep a wider first correlation band of 0.4–10 Hz to allow for uncertainty and filter edges. At 10 Hz the slow-end wavelength is 0.068 km and two wavelengths fit a 0.15 km path. At lower frequencies longer paths are needed. The edited band spans v_slow/(3 fmax) to v_fast/(3 fmin), 0.023–2.67 km. Depth sensitivity kernels are broad, and the actual usable dispersion band is usually narrower than the correlation band.
- Set `clean.fs_hz: 25` (200/8) and `cc.fmax_hz: 10` (0.4 × 25). With five complete days, the cleaned samples at 200 Hz would occupy 50 × 5 × 86400 × 200 × 4 bytes ≈ 17.28 GB by init's estimate. At 25 Hz they occupy 2.16 GB, one eighth of that amount. Select a few well-covered days initially.
- The initial lag suggestion is 10/(0.6 × 0.68) + 4/0.4 ≈ 34.5 s, rounded up to `cc.maxlag_s: 40`; `cc.segment_s: 100` follows from max(2.5 × 40, 10/0.4). Allowing slower velocities lengthens the lag and segment, and extending the frequency band downward (lower `cc.fmin_hz`) also lengthens them. A larger fast bound raises init's suggested low-frequency edge because of the two-wavelength requirement.

Determine interpretable depths from dispersion QC and inversion tests. If init reports that the suggested band is too narrow, check the maximum path length, raw sampling rates and local velocity range. A broad range costs time and storage: for a longest path of 19 km and a fast bound of 3.2 km/s: slow bounds of 0.15 and 0.8 km/s give respective lag/segment lengths of 300/750 s and 75/200 s.
