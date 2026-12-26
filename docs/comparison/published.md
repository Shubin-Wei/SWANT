# Measured data against published results

[中文](published.zh.md) | English

With measured data there is no known truth. A published result is another estimate, with its own data, method and smoothing. Agreement supports both, and a difference does not tell by itself which one is right.

## Western United States: phase velocities

**Data.** 20 stations of the USArray Transportable Array around the Uinta Mountains, vertical records at 1 Hz, December 2007 and January 2008 ([doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)).

**Published result.** The phase-velocity maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)). They also come from the noise recorded by this network, but by another method and with many more stations.

**What was done.** The whole chain from the download to `swant maps`. Then SWANT / USANT15 − 1 was taken in two ways: pair by pair, with USANT15 averaged along the path, and pixel by pixel on the maps, at 108 pixels within the network.

![Phase velocities against the published maps](../../examples/workflows/regional/figures/comparison.png)

*(a) Phase velocities of all pairs, their median, and the median of USANT15 over the area. (b) SWANT minus USANT15, median and spread: for 73 to 165 pairs at each period, and for the pixels of the maps. SWANT 4.0.0, `examples/workflows/regional`.*

![Maps of USANT15 and SWANT and their difference](../../examples/workflows/regional/figures/comparison_maps.png)

*USANT15, SWANT and their difference at 10 s (a–c) and 20 s (d–f).*

**What follows.**

- From 10 to 25 s the velocities agree to 0.3–0.4 % in the median. SWANT is lower at every period, by 1.0 % at 8 s.
- The maps show the same structures at 8–15 s (correlation 0.79–0.91). At 20 and 25 s the velocities vary by only 1.1 % over the area, about as much as the two results differ, and the correlation is lower (0.69–0.70).
- At 8–12 s the anomalies of SWANT are stronger (at 8 s velocities vary by 4.6 % against 3.0 %). The two sets of maps have different resolution and were not filtered to the same one, so this says nothing about which strength is right.

## Southern Tibet: radial anisotropy

**Data.** Correlations of Rayleigh waves (ZZ, 59 stations) and Love waves (TT, 61 stations) published by Wang et al. (2026, data: [doi:10.5281/zenodo.18767697](https://doi.org/10.5281/zenodo.18767697)).

**Published result.** Their model of Vs and radial anisotropy, from adjoint tomography of the same correlations ([doi:10.1029/2026GL123600](https://doi.org/10.1029/2026GL123600)).

**What was done.** `swant cc` read the correlations; `disp`, `inv` and `joint` followed for both waves. This gave 24 348 phase velocities of Rayleigh and 16 358 of Love waves. The two models were compared at 559 nodes inside the array that rays of both waves cross. The paper defines radial anisotropy as 100 (Vsh − Vsv) / Vs, in percent, with the Voigt average Vs. SWANT divides by the mean of Vsh and Vsv instead, which changes values up to 10 % by less than 0.2 percentage points.

The text of the paper does not say where its depths start, so this had to be assumed. They were taken 5 km deeper below the ground than written, as if they counted from sea level: with this shift the model predicts the measured travel times to 0.7 % on average, without it they come out 1.0–1.9 % too short.

![Mean Vs and radial anisotropy against depth, and the misfit](figures/published_profiles.png)

*(a, b) Vs and radial anisotropy of the two models, means over the nodes. (c) Misfit of the travel times in SWANT: each wave alone, one Vs for both, Vsv with Vsh/Vsv. SWANT 4.1.0.*

![Maps of Vs and radial anisotropy of the two models](figures/published_maps.png)

*Vs at 20 km (a, b) and radial anisotropy at 20 km (c, d) and 50 km (e, f), depths below the ground; triangles: stations. Away from the stations no rays pass, and the values of SWANT there come from the smoothing. (b, d, f) drawn from the data of Wang et al. (2026), CC BY 4.0.*

**What follows.**

- **Vs** agrees on average within 2.3 % from 15 to 50 km. From 6 to 10 km SWANT is 5–8 % faster. The pattern agrees moderately at 8–30 km (correlation 0.36–0.53) and not at 50 km (−0.10).
- **Radial anisotropy has the same sign at 20 km and opposite signs at 40–50 km.** The patterns agree little at any depth (correlation 0.13–0.27 down to 20 km, −0.14 to −0.45 below). Without the shift of 5 km the signs are still opposite. The authors give 2.5 % as the smallest anisotropy their data resolve; the published mean is 2.7–3.4 % at 30–50 km.
- When travel times are computed from the published model and inverted by SWANT along the same paths, its positive sign comes back (+2.9 % at 40 km, +3.4 % at 50 km).
- The measured Love velocities differ from those the published model predicts by about 1 %: they are faster at 7–13 s and slower at 20–33 s. This is enough to turn the sign: Love waves of 8–18 s that are 1 % faster raise the anisotropy at 20 km by 3.3 and lower it at 50 km by 6.8 percentage points.
- The values at 40 and 50 km are averages over nearly the whole crust. Holding them at +3 % adds only 0.01–0.02 percentage points to the misfit of either wave.
- One Vs for both waves fits nearly as well as each wave alone, so these data hardly ask for anisotropy.

These correlations do not fix the sign of the radial anisotropy below 30 km, neither the negative nor the positive one, and it should not be interpreted there. For your own data this means: compare the fit with one Vs first, and [test](../tutorial/joint.md#read-the-result) how far a small change of the velocities moves the deepest nodes.
