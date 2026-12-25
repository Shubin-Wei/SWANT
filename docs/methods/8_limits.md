# 8. Limits

[中文](8_limits.zh.md) | English

What the method cannot do, or does only under conditions, with the size of the effect where it has been measured. The numbers come from the synthetic tests of [section 9](9_accuracy.md) unless stated otherwise.

## Directional noise

Isotropic noise is assumed. Directional noise can introduce a systematic bias in phase velocities (Tsai 2009); neither branch setting corrects this bias. For areal arrays `disp.direction_correction` takes it off phase velocities ([section 5](5_dispersion.md)), assuming plane waves: sources inside or near the array are not described. It removes less where higher modes or strong lateral changes add to the correlations. A line array does not show where the noise comes from and has no correction.

## Noise sources inside or near the array

A source far away sends nearly plane waves, and those in line with a pair give the arrival r/c. A source close by, at distances r_A and r_B from the two stations, gives an arrival at |r_B − r_A|/c. This is earlier than r/c unless the source lies on the line through the stations, outside the segment between them, so it appears as a wave that is too fast or, near zero lag, as a false arrival. A source that is steady in time stays in the stack however many days are added.

Published examples: on a glacier with a meltwater shaft inside a 13-station array, false arrivals dominated the correlations at 2.5–6 Hz; leaving out its eigenvector and equalizing the others lowered the signal-to-noise ratio and did not remove all of them ([Sergeant et al. 2020](https://doi.org/10.5194/tc-14-1139-2020), section 4). In synthetic and urban data, sources beside a nearly linear array distorted and broke the dispersion images of methods that assume plane waves ([Zhang et al. 2022](https://doi.org/10.1016/j.jappgeo.2022.104755)).

SWANT does not correct for such sources. `swant sources` searches for them and lists the paths they disturb ([page 3b](3b_noise_sources.md)); it misses weak ones and many of those outside the array. Another sign is an arrival before the surface wave in `ccf_sections.png` that affects only some of the pairs. Strong scatterers near the array can look the same.

## Higher modes

The method targets the fundamental Rayleigh mode; a higher mode of comparable amplitude mixes with its phase (synthetic results in [section 9](9_accuracy.md)). The two separate only over an aperture or path of about 2π / (k₀ − k₁), k₀ and k₁ their wavenumbers, 5–8 km at 0.8–1.1 Hz in the example model. A structure smaller than that, sensed at such frequencies, is recovered weakly or not at all on a line, and its signal can appear too deep (the line example shows a false high of about +13 % at 2 km below the pluton, which lies at 0.6–1.6 km; +8 % with the true dispersion).

`disp.higher_mode_model` ([section 5](5_dispersion.md)) takes the bias off the phase velocities, but does not restore structures smaller than that length. On a synthetic line whose higher mode varies in strength, the correlation of the inverted with the true anomalies rose from 0.55 to 0.71 at 0.75 km depth and from 0.46 to 0.71 at 1 km, while the false high at 2 km below the pluton grew from 13 to 19 %. With the true phase velocities in place of the same values it is still 10 %: a single line resolves depth no better in this band. Most of the rest comes from the errors left at 0.8 Hz and below (12 % with the true values there only). On the areal array the anomalies became stronger (slope 0.43 → 0.48 at 0.4 km), but the correlation at 0.75–1.5 km fell by 0.04–0.06. Group velocities are not corrected.

A slow basin leaves a weak false low beneath it (−3 to −4 % below the −30 % basin of the areal example).

## Topography

Without `data.topography` distances are on the ellipsoid. Over steep terrain the path along the ground is longer than that, and the measured velocities are too low by the same ratio: 1.5 % (phase) and 2.1 % (group) in the median, more than 3.7 % and 4.9 % on one path in twenty, on a synthetic array in mountains with a root-mean-square slope of 0.3 (17°). With the elevations the errors were those on level ground ([section 5](5_dispersion.md#steep-ground-datatopography)).

The waves follow only relief that is long against the wavelength. Shorter relief scatters them, which can slow them down or speed them up, and is left out. The correction can be trusted where the smoothing keeps at least half of the extra length of the ground, that is, where most of the relief is longer than three wavelengths. In simulations of the elastic wave equation over 20 km of rough ground (two-dimensional, rms slopes of 0.15–0.3) it then left a quarter of the effect on average and 40 % at most. At longer wavelengths it is hardly better than none: the phase was off by the equivalent of 0.01–0.2 km, up to 1 % of the path, and by up to 0.5 km where undulations of about two wavelengths scatter much of the wave into the ground. What is left grows with the square of the slope; at slopes of 0.1 it is six times smaller than at 0.25. Slopes above 0.3 have not been tested.

`swant disp` writes the frequency from which the correction can be trusted to `params.yaml` (`topography_trusted_from_hz`), and warns of the frequencies below it with an upper limit of the error. Leave those out with `inv.band_hz` if the error matters. Correcting them would need a simulation of the complete wave field over the terrain.

Depths in the model are below the smoothed ground, not below sea level.

## Vp/Vs and density

By default Vp and density follow Brocher (2005). For very low Vs (0.25–0.4 km/s), Brocher's Vp/Vs is approximately 4.2–5.7. If the actual Vp/Vs is lower, predicted phase velocities and inferred Vs can be biased. For known dry shallow ground, a physically justified constant (e.g. 1.8) can be set with `inv.vp_vs_ratio`. It applies at all depths to the starting model, 3-D inversion, checkerboard and model references. Density continues to use the original Brocher Vp(Vs).

In borehole logs Vp scatters about its relation with Vs by a factor of 1.05–1.25 (one standard deviation; Nagashima & Kawase 2021), and their mean relation lies within 6 % of Brocher's at Vs 0.4–1 km/s. In layered models such a scatter changed the phase velocities at 0.5–5 Hz by 0.4–9 % and the inverted Vs by less than 3 % in the uppermost 0.2 km but by up to 26 % between 0.3 and 1.6 km: Vp matters most for the deep part. `swant resolution --errors` includes it ([section 7](7_resolution.md#errors-of-vs-swant-resolution---errors)). A dry layer above a water table no deeper than 20 m changed the phase velocities by less than 1 %.

## Attenuation

Rock and soil absorb energy, and waves of higher frequency then travel slightly faster. For body waves with a quality factor Q that does not depend on frequency ([Liu et al. 1976](https://doi.org/10.1111/j.1365-246X.1976.tb01261.x); Aki & Richards 2002, chapter 5)

```math
\frac{v(f_2)}{v(f_1)} \approx 1 + \frac{1}{\pi Q}\ln\frac{f_2}{f_1}
```

For surface waves this is applied to Vp and Vs of every layer. On a uniform half-space the phase velocity changes by nearly the same amount; on a layered model by about c/U times as much, because the wave also samples other depths. From 0.5 to 5 Hz:

| Q of S waves | Body wave | Rayleigh wave, soft layers over rock (Vs 0.4–2.8 km/s) |
|---|---|---|
| 20 | 3.7 % | 4.2–4.6 % |
| 50 | 1.5 % | 1.7–1.8 % |
| 80 | 0.9 % | 1.0–1.1 % |

(the range: Q of P waves twice that of S waves, or equal to it). By default SWANT computes dispersion for purely elastic layers and takes this part as structure, so Vs constrained by high frequencies comes out slightly too high relative to Vs constrained by low ones. On loose sediments, where Q is low, the effect is not negligible. Give the Q of S waves with `inv.qs`, a number or a profile, to take it out before the inversion ([section 6](6_inversion.md#attenuation)); SWANT does not measure Q, and a wrong Q leaves the corresponding part. The Vs obtained is then that at `inv.qs_reference_hz`; without `inv.qs` it is that at the frequencies measured. Either lies below velocities from borehole logs or laboratory samples, which use much higher frequencies.

## Rays of group travel times

Group travel times are computed along rays in the group-velocity map. In theory the group time is the group slowness integrated along the phase ray (the ray of the phase-velocity map); the two differ where the two maps bend the rays differently, and only `inv.data: group` and `both` are affected. On the two synthetic structures the group times are within 0.15 % of the exact integral for 95 % of the pairs and periods (at most 0.44 %, in and around a basin 30 % slower), well below the errors of the measured group velocities.

## Anomalies about as small as the wavelength

By default the inversion assumes that a wave travels along a thin ray. A real wave also passes around a small body, and the delay fades behind it. The table gives the delay of the phase as a share of the delay along the ray, for a circular anomaly 5 % slower than its surroundings and halfway between the stations. It comes from the exact solution for a wave on a phase-velocity map (two-dimensional; without conversion to other modes):

| Diameter of the anomaly | Path of 4 wavelengths | 6 wavelengths | 10 wavelengths |
|---|---|---|---|
| 0.5 wavelength | 30 % | 25 % | 19 % |
| 1 wavelength | 63 % | 51 % | 39 % |
| 2 wavelengths | 116 % | 100 % | 78 % |

Bodies up to about one wavelength therefore come out too weak, more so on longer paths. The tests supplied with SWANT do not show this: the checkerboard and the averaging kernels use the travel times of the inversion, and those of the synthetic examples are computed along straight rays, so they look better than real data would at this scale.

`inv.travel_times: waves` computes the waves around such bodies ([section 6](6_inversion.md#travel-times-of-waves-invtravel_times-waves)). The table compares the two on travel times of simulated waves (SPECFEM2D): 64 stations on 18 × 18 km, circular bodies with Vs and Vp 5 % lower down to 2 km, measurement errors of 0.012 periods, one phase-velocity map per frequency. The numbers are the mean velocity change inside the body divided by the true one.

| Diameter of the body | Rays, weight 0.15 | Waves, weight 0.15 | Rays, weight 0.05 | Waves, weight 0.05 |
|---|---|---|---|---|
| 0.5 wavelength | 0.28 | 0.45 | 0.30 | 0.68 |
| 0.8 wavelength | 0.48 | 0.64 | 0.50 | 0.79 |
| 1 wavelength | 0.54 | 0.66 | 0.58 | 0.77 |
| 1.7 wavelengths | 0.76 | 0.81 | 0.77 | 0.85 |
| 2.5 wavelengths | 0.80 | 0.83 | 0.81 | 0.87 |

What is still missing with waves is mostly taken away by the smoothing: a smaller weight brings more of it back, which it hardly does with rays. In the 3-D inversion of the same times at 0.5–2 Hz (weight 0.15) the Vs change of a body 1.8 km wide, 0.4–2.2 wavelengths, came back as 0.17 with rays and 0.47 with waves, that of one 3.7 km wide as 0.46 and 0.58.

There is a limit that no calculation overcomes. A body much smaller than the wavelength scatters in proportion to its area times its velocity change. In the array above, at 1 Hz (1908 paths), a small strong and a wider weak body with the same product could not be told apart below about 0.3 wavelengths, though a body 5 % slower was detectable down to about 0.2. Only higher frequencies, or more and more accurate travel times, go further.

## Cycle counts on paths through strong anomalies

Cycle counts depend on the reference being within `disp.reference_error` of the pair's velocity at the anchoring frequency. On a pair that crosses a strong anomaly this can fail (the class "reference too far off" of [section 9](9_accuracy.md)), and a count off by one gives a relative velocity error of about one wavelength divided by the path length, of the same size as the real lateral variation. The phase-curve diagnostic and spatial consistency check ([section 5](5_dispersion.md)) may then have difficulty distinguishing the error from structure. A 3-D model as reference ([section 4](4_reference.md)) helped on an areal array, but on a line it raised the share of wrong values in this class from about 5 % to 60 %.

## What the error does not contain

The jackknife standard deviation quantifies repeatability over temporal sub-stacks. Systematic errors due to reference, cycle selection and directional noise require separate assessment ([section 5](5_dispersion.md)).

It leaves out errors of the cycle count: every sub-stack is read on the cycle of the full stack. It also leaves out waves near the arrival that repeat every day. At high frequencies two wave packets of similar height can follow each other; if the group time moves from one to the other, the phase velocity drifts to another cycle over the next frequencies, and neither the error nor the SNR, whose noise is taken from the late part of the correlation, shows it. To look for such values, run `swant disp` on two parts of the dates and compare; parts that agree can still share the same error.

The limit is in the correlation itself. A second wave that overlaps the direct one with ρ times its amplitude turns the phase by at most arcsin ρ, less than a quarter of a cycle, as long as ρ < 1; for ρ > 1 the phase read is that of the other wave, and the correlation of a single pair no longer tells which of the two is the direct one. On synthetic correlations with repeating extra waves (3.2–4.4 Hz, 12 % of the values half a cycle or more off), 87 % of the wrong values lie at or above the first frequency where ρ > 1. Isolating with predicted group-time curves, comparing the two lag sides and comparing the phase step with the group time all lost too many correct values for the wrong ones they removed.

Direct waves in even noise look the same at positive and negative lags; a wave from a source on one side does not. `swant disp` therefore warns of the frequencies where the two sides differ by a quarter of a cycle or more on over 10 % of the accepted values (50 % for unrelated sides; the 10 % is a convention; `side_gap` in `measurements.h5` holds the difference of every value). Noise from one direction, with no direct wave on the other side, raises the warning too (`noise_direction.png` of `swant cc`). The warning concerns the frequency, not single pairs, and extra waves that are equal on both sides do not raise it. What helps is other data: stations less than half a wavelength apart, which separate waves by direction, or a recording time without the source.

## Group velocity and filter width

Group velocity depends on filter bandwidth. A wide band mixes arrivals at neighbouring frequencies where dispersion changes rapidly. Narrowing the band reduces time resolution and can make nearby arrivals harder to separate.

## Lateral resolution at depth

Lateral resolution coarsens with depth: the periods that sense a deeper layer have longer wavelengths (fundamental-mode Rayleigh waves have strong depth sensitivity near a third of a wavelength; Fang et al. 2015), fewer paths and overlapping depth kernels. A checkerboard smaller than about one such wavelength therefore comes back at depth with a small slope even where its pattern is still recognized. In comparisons on the deep synthetic examples, the original DSurfTomo recovers similar or smaller amplitudes at comparable travel-time misfit, consistent with limited depth sensitivity. With few scored nodes and noisy travel times on a line, the four-phase mean and range help assess recovery stability. For interpretation using path coverage, checkerboard size and line-array statistics see [tutorial section 5](../tutorial/5_resolution.md).

## The shallowest part

Near-surface resolution is primarily an average over a depth interval. Above about λ_min/3 to λ_min/2, λ_min the shortest wavelength inverted (logged by `swant inv`; Foti et al. 2018; Cox & Teague 2016; Garofalo et al. 2016), the dispersion constrains the mean Vs there but not its gradient, and the smoothing of the 1-D starting model (first differences of ln Vs) and the reflected end of the 3-D vertical smoothing give that part a nearly uniform velocity. Where the true velocity rises steeply from the surface, the surface node comes out too fast: by 19–30 % on synthetic models with such gradients, while their shortest-period velocities change by less than the noise.

Read the nodes above λ_min/3 as the average of that layer; independent near-surface information (active-source surveys, boreholes) can be given with `inv.start_model_file`.
