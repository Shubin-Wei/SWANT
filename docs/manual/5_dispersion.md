# 5. Phase and group velocity of a pair

[中文](5_dispersion.zh.md) | English

For every pair of stations and every frequency, `swant disp` finds the arrival of the surface wave, reads its time and its phase, and turns them into the group velocity U and the phase velocity c. The method is *frequency–time analysis* (FTAN; Levshin et al. 1972; [Bensen et al. 2007](https://doi.org/10.1111/j.1365-246X.2007.03374.x)).

## The measurement in five steps

![Frequency–time analysis of one correlation](../figures/manual/xu2021_fig8.png)

*Measurement on one correlation, distance 4.79 km. (a) Correlation before (black) and after (red) cutting out the surface wave. (b–d) The correlation filtered at each frequency, one row per frequency; crosses: wave crests chosen by three methods. (e–g) The phase velocities that follow. Grey curves in (f, g): the same phase with one or more cycles added or removed. Figure 8 of [Xu et al. (2021)](https://doi.org/10.1093/gji/ggab260), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

**1. One signal.** The positive lags and the reversed negative lags are averaged. This is the *symmetric component* ((a) in the figure). The average reduces the effect of noise that is stronger on one side.

**2. Filter.** The signal is filtered around each frequency f with a Gaussian,

```math
G(f') = \exp\left[-\alpha\left(\frac{f'-f}{f}\right)^2\right]
```

A large α means a narrow filter: a sharp frequency, but a blurred time. The best balance depends on the number of wavelengths r/λ between the stations ([Inston et al. 1971](https://doi.org/10.1111/j.1365-246X.1971.tb01815.x)). SWANT therefore lets α grow with it, between 5 and 50:

```math
\alpha = 5\sqrt{\frac{\max(r/\lambda,\,3)}{3}}\ \ \text{(first pass)}, \qquad \alpha = 5\,\frac{\max(r/\lambda,\,3)}{3}\ \ \text{(second pass)}
```

For paths of hundreds of kilometres, α is at least the value used by [Yao et al. (2006)](https://doi.org/10.1111/j.1365-246X.2006.03028.x) for that distance.

**3. Group velocity.** The filtered signal is a wave packet. The time t<sub>g</sub> at which its envelope is largest gives

```math
U = \frac{r}{t_g}
```

The packet is searched within a window of velocities around the reference (`disp.group_window`, 30 % by default and wider for slow arrivals). The arrivals of all frequencies are chosen together, so that they form one continuous curve. Each arrival is assigned to the frequency the signal really has at t<sub>g</sub>, which can differ from the centre of the filter.

**4. Second pass.** The group times of the first pass predict how the packet spreads. Removing this spread squeezes the whole surface wave into one short pulse (*phase-matched filter*; Herrin & Goforth 1977). The pulse is cut out, which removes higher modes and late scattered waves, and steps 2 and 3 are repeated.

**5. Phase velocity.** With Φ the phase of the pulse at the frequency f, the travel time of the phase and the phase velocity are

```math
t_p = \frac{\pi/4-\Phi}{2\pi f} + \frac{N}{f}, \qquad c = \frac{r}{t_p}
```

The π/4 comes from the far-field form of the Bessel function on [page 3](3_correlation.md#from-noise-to-a-wave-between-two-stations). For short paths this form is not exact, and SWANT adds the small difference from the Hankel function H₀⁽²⁾(kr). N is the number of whole cycles.

## The number of cycles

The phase does not contain N. The grey curves in (f) and (g) of the figure show the choices: neighbouring values of N differ in velocity by about the fraction λ/r. At 2 wavelengths this is 50 %, and the right curve is easy to choose. At 10 wavelengths it is only 10 %.

SWANT therefore fixes N at the lowest frequency of a pair, where the waves are longest, by choosing the value closest to the reference. This choice is safe as long as the reference is off by less than half a cycle. With e the relative error of the reference, this means

```math
\frac{r}{\lambda} \le \frac{1}{2e}
```

For e = 0.1 (`disp.reference_error`) the limit is 5 wavelengths. A pair whose measurement begins on a longer path is not used.

From there N is followed upwards. The group times predict how the phase time t changes from one frequency to the next:

```math
\omega_k\,t_{k} = \omega_{k-1}\,t_{k-1} + \tfrac{1}{2}\left(t_{g,k}+t_{g,k-1}\right)\left(\omega_k-\omega_{k-1}\right)
```

The cycle nearest to the prediction is taken. When the phase misses the prediction by more than 0.3 cycles (`disp.slip_cycles`), the curve ends there. At the end, the group velocity computed from the slope of c is compared with the measured U. Where they differ by more than 30 %, a cycle was lost, and the rest of the curve is dropped.

## Errors and quality control

**Error.** The measurement is repeated g times, each time without one of the g sub-stacks (days) of the correlation. The scatter of the results gives the standard error (*jackknife*; Efron & Stein 1981):

```math
\sigma^2 = \frac{g-1}{g}\sum_{i=1}^{g}\left(c_i-\bar c\right)^2
```

c<sub>i</sub> is the velocity without day i and c̄ the mean of all c<sub>i</sub>. For days of different length the form of [Busing et al. (1999)](https://doi.org/10.1023/A:1008800423698) is used. This error measures how well the velocity repeats in time. It does not contain errors that are the same on all days ([assumptions](../limits.md#errors-of-the-velocities)).

**Quality control.** A value is kept when it meets all of these:

| Criterion | Default | Source |
|---|---|---|
| Signal-to-noise ratio: envelope peak over the root-mean-square of the late, wave-free part | ≥ 10 | [Bensen et al. (2007)](https://doi.org/10.1111/j.1365-246X.2007.03374.x), [Lin et al. (2008)](https://doi.org/10.1111/j.1365-246X.2008.03720.x) |
| Path length, for c | ≥ 2 λ | between the 1 λ of [Luo et al. (2015)](https://doi.org/10.1093/gji/ggv043) and the 3 λ of Bensen et al. (2007) |
| Path length, for U | ≥ 3 λ | Bensen et al. (2007) |
| Relative jackknife error | ≤ 2 % | convention |
| Length of the curve without a break | ≥ 6 frequencies | convention |
| Difference from a smooth map fitted to all pairs, for c | ≤ 3 standard deviations | [Bensen et al. (2008)](https://doi.org/10.1029/2007JB005248) |

Values that fail stay in `measurements.h5` with the reason and are left out of `dispersion.csv`.

**Steep group velocities.** Where the group velocity falls steeply with frequency, as on soft sediments, the wide filters of short paths make the phase velocity slightly too low. In a synthetic line, paths of 2–5 wavelengths were about 2 % too slow where U fell by more than 10 % for a frequency increase of 10 %, and paths of more than 7 wavelengths less than 1 %. The median of U at each frequency is in `median_vs_reference.csv`.

## Love waves

Love waves shake the ground across their direction of travel. The two horizontal channels are first turned to north and east, then, for each pair, to the directions along the path (*radial*, R) and across it (*transverse*, T).

![Correlations of the vertical, radial and transverse components](../figures/manual/acevedo2022_fig3.png)

*Correlations against distance for (a) vertical, (b) radial and (c) transverse components. Rayleigh waves appear in (a) and (b), Love waves in (c). Figure 3 of [Acevedo et al. (2022)](https://doi.org/10.5194/se-13-659-2022), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

Both horizontal components are whitened with one common spectrum, √(|N|² + |E|²). Whitening each alone would change the direction of motion.

For even noise with the power P<sub>L</sub> of Love and P<sub>R</sub> of Rayleigh waves, the correlations of the two components are ([Haney et al. 2012](https://doi.org/10.1111/j.1365-246X.2012.05597.x))

```math
\begin{aligned}
\mathrm{TT} &\propto P_L\,[J_0-J_2](k_L r) + P_R\,[J_0+J_2](k_R r) \\
\mathrm{RR} &\propto P_R\,[J_0-J_2](k_R r) + P_L\,[J_0+J_2](k_L r)
\end{aligned}
```

The second term of TT is a remainder of Rayleigh waves. It fades quickly with distance: for equal powers it is 8 % of the first term at 2 wavelengths and 4 % at 4. In the array spectrum it can be removed altogether, because a combination of TT and RR contains Love waves only ([Hu et al. 2020](https://doi.org/10.1029/2020JB019630)):

```math
I(\omega,c) = \int\left[\mathrm{TT}\,J_1'(kr) + \mathrm{RR}\,\frac{J_1(kr)}{kr}\right] r\,\mathrm{d}r
```

The measurement of a pair is the one above, applied to TT, with H₀⁽²⁾ − H₂⁽²⁾ in place of H₀⁽²⁾. How to run it: [Love waves](../guide/radial_anisotropy.md#love-waves).

### Azimuths of the horizontal channels

All this needs the true azimuth of each channel. `swant orient` finds wrongly oriented sensors from the noise itself. Write the horizontal motion as a complex number, north + i east. Two stations much closer than a wavelength move together. If their sensors are turned by θ<sub>i</sub> and θ<sub>j</sub>, the mean product of their records H has the phase

```math
\arg\,\langle \overline{H_i}\,H_j\rangle = \theta_i-\theta_j
```

([Grigoli et al. 2012](https://doi.org/10.1111/j.1365-246X.2011.05316.x)). The angles of all stations follow from all close pairs together. The sensors that disagree with the majority are listed.

## Corrections

The following corrections are off by default. Each is switched on by one setting.

### Noise from one side

When the noise comes from all sides, the phase of a pair gives the true velocity. When it does not, the velocity is biased.

![Energy of the noise by azimuth, and velocity errors before and after the correction](../figures/features/noise_direction.svg)

*Synthetic records with noise mostly from 240°. Left: energy of the noise by azimuth, true (colours) and estimated (line). Right: median error of the phase velocity against the azimuth of the path, for paths of 2–3 wavelengths, before and after the correction.*

A smooth variation of the energy does little harm: with the east 4.5 times as strong as the west, the errors of paths of 4 wavelengths stay near zero. A narrow beam does more. With 80 % of the energy from a sector of 45°, paths at 40–65° from the middle of the beam are off by up to 14 %, those within 25° of it by less than 1 %.

With E(θ) the noise energy from the direction θ, the correlation of a pair at the azimuth φ is

```math
C(f)=\frac{1}{2\pi}\int_0^{2\pi}E(\theta)\,e^{\,i k r\cos(\theta-\varphi)}\,\mathrm{d}\theta
```

and for a smooth E the relative error of c is ([Weaver et al. 2009](https://doi.org/10.1121/1.3203359); [Froment et al. 2010](https://doi.org/10.1190/1.3483102))

```math
\frac{\delta c}{c} \approx \frac{E''(\varphi)}{2\,E(\varphi)\,(kr)^2}
```

E″ is the second derivative with azimuth. The error falls with the square of the path length in wavelengths. With `disp.direction_correction`, SWANT estimates E(θ) from the correlations of all pairs, computes C(f) for each path, measures it like the data, and takes the error off c, after [Yao & van der Hilst (2009)](https://doi.org/10.1111/j.1365-246X.2009.04329.x). It needs an areal array.

### Higher mode

Sometimes the first higher mode travels with nearly the same group velocity as the fundamental mode. The two then arrive together, and no filter separates them. The measured phase is that of their sum. With q the strength of the higher mode relative to the fundamental,

```math
C(f)=\frac{J_0(k_0 r)+q\,J_0(k_1 r)}{1+q}
```

Given a model from a first inversion (`disp.higher_mode_model`), SWANT computes the wavenumbers k₀ and k₁ of both modes, estimates q from the correlations of all pairs, measures this C(f) like the data, and subtracts the phase error. The frequency at which the higher mode begins is taken from the correlations and not from the model, whose deep part may be wrong. Near the lowest frequency compare the velocities with and without the correction; the correction of every value is `mode_delay` in `measurements.h5`. Comparing data and synthetics through the same filters follows [Gee & Jordan (1992)](https://doi.org/10.1111/j.1365-246X.1992.tb00584.x).

### Topography

A surface wave follows the ground, which is longer than the line on the map. With an elevation grid h(x, y) in `data.topography`, a step (dx, dy) has the length

```math
\mathrm{d}s^2 = \mathrm{d}x^2 + \mathrm{d}y^2 + \left(\frac{\partial h}{\partial x}\mathrm{d}x + \frac{\partial h}{\partial y}\mathrm{d}y\right)^2
```

A wave does not follow bumps much smaller than its wavelength. The elevation is therefore first smoothed with a Gaussian of standard deviation 2.5 λ/(2π) ([Köhler et al. 2012](https://doi.org/10.1007/s10950-011-9264-5); [Hao et al. 2024](https://doi.org/10.1029/2023JB027454)). On a steady slope of 0.2, ignoring topography makes velocities about 2 % too low.

### Attenuation

Rock that absorbs waves also makes them dispersive: high frequencies travel faster than low ones, even in uniform ground. For a quality factor Q, a wave speed V changes with frequency as ([Liu et al. 1976](https://doi.org/10.1111/j.1365-246X.1976.tb01261.x))

```math
V(f) = V(f_0)\,(1+e), \qquad e = \frac{\ln(f/f_0)}{\pi Q}
```

Given Q in `inv.qs`, the inversion takes this effect out. If all speeds change by the factor 1 + e, the wave of frequency f is the wave that elastic ground would carry at f′ = f/(1 + e), and c(f) = (1 + e) c₀(f′), where c₀ is the elastic velocity. The resulting Vs refers to the frequency f₀ (`inv.qs_reference_hz`, 1 Hz). The effect matters in soft ground with Q of a few tens.

## Literature

- Measurement: [Bensen et al. (2007)](https://doi.org/10.1111/j.1365-246X.2007.03374.x), [Lin et al. (2008)](https://doi.org/10.1111/j.1365-246X.2008.03720.x), [Yao et al. (2006)](https://doi.org/10.1111/j.1365-246X.2006.03028.x)
- Uneven noise: [Tsai (2009)](https://doi.org/10.1111/j.1365-246X.2009.04239.x), [Yao & van der Hilst (2009)](https://doi.org/10.1111/j.1365-246X.2009.04329.x)
- Horizontal components: [Haney et al. (2012)](https://doi.org/10.1111/j.1365-246X.2012.05597.x), [Takagi & Nishida (2022)](https://doi.org/10.1093/gji/ggac225)
