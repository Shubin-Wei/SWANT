# Validation

[中文](validation.zh.md) | English

Results of SWANT are compared here with known models and with published results from the same region. Except for Alaska, each figure shows the reference, the result of SWANT and the difference between them.

## Synthetic data

### Dense array

The records of the tutorial [Dense array](tutorials/dense.md) are computed for a known model with a basin, a fault zone and a granite body.

![Vs at three depths: true, SWANT, difference](figures/validation/dense.svg)

*Vs at 0.4, 1 and 2 km.*

The median difference is 11 % at 0.2 km and at most 6 % between 0.4 and 2 km. The correlation of the maps is 0.66–0.95. The large differences have three causes:

- at the surface the result is too fast, because the shortest waves average over the upper 0.2–0.3 km;
- in and below the basin it is too slow, because its sharp bottom is smoothed over depth;
- beside the fault zone the slow strip is wider and weaker than the true one.

The [tutorial](tutorials/dense.md#comparison-with-the-true-model) shows sections through both models, and [Line of stations](tutorials/line.md#comparison-with-the-true-model) the same comparison for a line.

### Radial anisotropy

The model has two areas in which Vsh is 10 % higher or 10 % lower than Vsv, from the surface to 1 km. The correlations of 36 stations are computed from theory, with 2 % noise.

![Vsh/Vsv at three depths: true, SWANT, difference](figures/validation/joint.svg)

*Vsh/Vsv − 1 at 0.2, 0.5 and 0.75 km.*

The signs and places of both areas are right. At 0.2 km their medians are +11 % and −8 %. Deeper down, the area with Vsh > Vsv has faded to 3 % at 0.5 km, while the other one still has −9 % at 0.75 km.

Outside the two areas the true value is zero. There 90 % of the nodes lie between −2 % and +7 % at 0.2 km, and between −5 % and +2 % at 0.5–0.75 km. In this example anisotropy below about 5 % should therefore not be interpreted.

## Western United States: phase velocities

**Data.** Vertical records of 92 stations of the USArray Transportable Array (network [TA](https://doi.org/10.7914/SN/TA)), October to December 2008; the records of the tutorial [Regional network](tutorials/regional.md).

**Reference.** The phase-velocity maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)), from the ambient noise recorded by the whole network.

![Phase velocity at three periods: published, SWANT, difference](figures/validation/usant15.svg)

*Phase velocity at 10, 15 and 25 s.*

Along the paths of 3200–3500 pairs, the median difference is at most 0.2 % at all periods from 8 to 25 s, and the spread is 0.7–0.9 %. The maps correlate with 0.91–0.98. The largest differences are at 10 s below the Yellowstone caldera, where SWANT is more than 4 % slower.

## Alaska: azimuthal anisotropy

**Data.** Vertical records of 186 stations of the USArray Transportable Array (network [TA](https://doi.org/10.7914/SN/TA)), January to March 2018.

**Reference.** The phase velocities and their azimuthal anisotropy by Liu et al. (2022, [doi:10.1029/2022JB024885](https://doi.org/10.1029/2022JB024885)). At the periods compared here they were also measured from ambient noise.

![Fast directions of the phase velocity at three periods, published and SWANT](figures/validation/alaska.svg)

*Fast directions of the phase velocity: published (red, thick) and SWANT (black, thin). The length is the strength. Only points where the signal exceeds the false signal are drawn.*

From 8 to 26 s the fast directions differ by 6–9° in the median; two random directions differ by 45°. The strengths agree less well: their correlation is 0.35–0.47, and at 8–14 s SWANT finds values that are higher by 0.15–0.5 percentage points. The phase velocities differ by at most 1.2 % in the median.

## Southern Tibet: radial anisotropy

**Data.** Correlations of Rayleigh waves (59 stations) and Love waves (61 stations) published by Wang et al. (2026, [doi:10.5281/zenodo.18767697](https://doi.org/10.5281/zenodo.18767697)).

**Reference.** Their model of Vs and radial anisotropy from adjoint tomography of the same correlations ([doi:10.1029/2026GL123600](https://doi.org/10.1029/2026GL123600)).

![Vs and radial anisotropy: published, SWANT, difference](figures/validation/tibet.svg)

*Vs at 20 km, and radial anisotropy at 20 and 50 km. Red: Vsh > Vsv; blue: Vsh < Vsv.*

From 15 to 50 km the mean Vs of the two models differs by at most 2.5 %; at 6–10 km SWANT is 4–7 % faster. Both models have Vsh > Vsv down to 30 km, with means of 1.4 % (published) and 2.5 % (SWANT) at 20 km.

Below 30 km the signs are opposite: at 50 km the mean is +2.7 % in the published model and −2.6 % in that of SWANT. These data do not settle the sign at this depth. A change of the Love-wave velocities by 1 % at 8–18 s changes the anisotropy at 50 km by about 7 percentage points, and the measured Love-wave velocities differ from those of the published model by about that much.

:::{note}
The means are over the points that rays of both waves cross. The depths of the published model are taken to count from sea level and are shifted by 5 km, the mean elevation of the stations.
:::

## Single calculations

The calculations inside SWANT are compared with exact solutions or independent programs. The comparisons are part of the test suite.

- **Phase and group velocity of layered ground:** the same as `surfdisp96` of DSurfTomo for 40 random models.
- **Sensitivity of the velocities to depth:** within 0.1 % of DSurfTomo.
- **Love waves in ground with Vsh ≠ Vsv:** within 0.01 % of a finite-element solution.
- **Travel times from the wave equation on a uniform map:** within 0.0014 periods of the exact solution.
