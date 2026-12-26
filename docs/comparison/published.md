# Measured data against published results

[中文](published.zh.md) | English

With measured data there is no known truth. A published result is another estimate, with its own data, method and smoothing. Agreement supports both, and a difference does not tell by itself which one is right.

## Western United States: phase velocities

**Data.** 20 stations of the USArray Transportable Array around the Uinta Mountains, vertical records at 1 Hz, December 2007 and January 2008 ([doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)).

**Published result.** The phase-velocity maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)). They also come from the noise recorded by this network, but by another method and with many more stations.

**What was done.** The whole chain from the download to `swant maps`. Then SWANT / USANT15 − 1 was taken in two ways: pair by pair, with USANT15 averaged along the path, and pixel by pixel on the maps, at 108 pixels within the network.

| Period (s) | Pairs | Median (%) | Spread (%) | Correlation | Maps: median (%) | Spread (%) | Correlation |
|---|---|---|---|---|---|---|---|
| 8 | 142 | −1.03 | 1.71 | 0.86 | −0.61 | 2.46 | 0.91 |
| 10 | 165 | −0.37 | 1.17 | 0.80 | −0.16 | 1.43 | 0.89 |
| 12 | 160 | −0.34 | 1.06 | 0.68 | −0.13 | 1.19 | 0.85 |
| 15 | 142 | −0.35 | 1.07 | 0.59 | −0.14 | 0.88 | 0.79 |
| 20 | 120 | −0.36 | 1.48 | 0.37 | −0.16 | 0.91 | 0.69 |
| 25 | 73 | −0.44 | 1.30 | 0.42 | −0.35 | 0.96 | 0.70 |

*SWANT 4.0.0. Script: `examples/workflows/regional`.*

![Phase velocities against the published maps](../../examples/workflows/regional/figures/comparison.png)

*(a) Phase velocities of all pairs, their median, and the median of USANT15 over the area. (b) SWANT minus USANT15, median and spread. (c–f) The maps at 10 and 20 s.*

**What follows.**

- From 10 to 25 s the velocities agree to 0.3–0.4 % in the median. SWANT is lower at every period, by 1.0 % at 8 s.
- The maps show the same structures at 8–15 s. At 20 and 25 s the velocities vary by only 1.1 % over the area, about as much as the two results differ, and the correlation is lower.
- At 8–12 s the anomalies of SWANT are stronger (at 8 s velocities vary by 4.6 % against 3.0 %). The two sets of maps have different resolution and were not filtered to the same one, so this says nothing about which strength is right.

## Southern Tibet: radial anisotropy

**Data.** Correlations of Rayleigh waves (ZZ, 59 stations) and Love waves (TT, 61 stations) published by Wang et al. (2026, data: [doi:10.5281/zenodo.18767697](https://doi.org/10.5281/zenodo.18767697)).

**Published result.** Their model of Vs and radial anisotropy, from adjoint tomography of the same correlations ([doi:10.1029/2026GL123600](https://doi.org/10.1029/2026GL123600)).

**What was done.** `swant cc` read the correlations; `disp`, `inv` and `joint` followed for both waves. This gave 24 354 phase velocities of Rayleigh and 16 341 of Love waves. The two models were compared at 559 nodes inside the array that rays of both waves cross. Two things had to be assumed about the published model. Its depths were taken 5 km deeper below the ground than written, as if they counted from sea level: with this shift the model predicts the measured travel times to 0.7 % on average, without it they come out 1.0–1.9 % too short. Its radial anisotropy was read as 200 (Vsh − Vsv) / (Vsh + Vsv), in percent; the other common definition, 100 (Vsh² / Vsv² − 1), has the same sign.

| Depth below ground (km) | Vs, SWANT (km/s) | Vs, published | Difference (%) | Correlation | Radial anisotropy, SWANT (%) | Published (%) | Correlation |
|---|---|---|---|---|---|---|---|
| 6 | 3.533 | 3.278 | +7.8 | 0.20 | +1.7 | +0.2 | 0.28 |
| 8 | 3.590 | 3.369 | +6.6 | 0.38 | +3.4 | +0.1 | 0.16 |
| 10 | 3.589 | 3.420 | +5.0 | 0.45 | +3.8 | +0.2 | 0.15 |
| 15 | 3.438 | 3.471 | −0.9 | 0.53 | +3.4 | +0.5 | 0.18 |
| 20 | 3.359 | 3.427 | −2.0 | 0.48 | +2.6 | +1.4 | 0.18 |
| 30 | 3.345 | 3.332 | +0.4 | 0.37 | +0.8 | +3.1 | −0.15 |
| 40 | 3.427 | 3.439 | −0.3 | 0.24 | −2.1 | +3.4 | −0.40 |
| 50 | 3.541 | 3.630 | −2.4 | −0.05 | −4.6 | +2.7 | −0.31 |

*SWANT 3.11.0; with 4.1.0 the anisotropy is −1.8 % at 40 km and −4.5 % at 50 km. Vs and radial anisotropy are means over the nodes. The tests below were made with 4.1.0.*

| Relative misfit (%) | Each wave alone | One Vs | Vsv and Vsh/Vsv |
|---|---|---|---|
| Rayleigh waves | 1.14 | 1.26 | 1.19 |
| Love waves | 1.13 | 1.15 | 1.01 |

**What follows.**

- **Vs** agrees on average within 2.4 % from 15 to 50 km. Above 10 km SWANT is 5–8 % faster. The pattern agrees moderately at 8–30 km and not at 50 km.
- **Radial anisotropy has the same sign at 20 km and opposite signs at 40–50 km.** Without the shift of 5 km the signs are still opposite.
- When travel times are computed from the published model and inverted by SWANT along the same paths, its positive sign comes back (+2.9 % at 40 km, +3.4 % at 50 km).
- The measured Love velocities differ from those the published model predicts by about 1 %: they are faster at 7–13 s and, with the first definition above, slower at 20–33 s. This is enough to turn the sign: Love waves of 8–18 s that are 1 % faster raise the anisotropy at 20 km by 3.3 and lower it at 50 km by 6.8 percentage points.
- The values at 40 and 50 km are averages over nearly the whole crust. Holding them at +3 % adds only 0.01–0.02 percentage points to the misfit of either wave.
- One Vs for both waves fits nearly as well as each wave alone, so these data hardly ask for anisotropy.

These correlations do not fix the sign of the radial anisotropy below 30 km, neither the negative nor the positive one, and it should not be interpreted there. For your own data this means: compare the fit with one Vs first, and [test](../tutorial/joint.md#read-the-result) how far a small change of the velocities moves the deepest nodes.
