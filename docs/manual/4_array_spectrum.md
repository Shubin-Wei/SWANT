# 4. Array spectrum and reference curve

[中文](4_array_spectrum.zh.md) | English

The phase of a wave repeats after every cycle, so the phase velocity of one pair can only be measured when its approximate value is known. The array gives this value: all pairs together form a spectrum that shows the average dispersion curve. This curve is the *reference* for the measurement of the single pairs.

## The F-J spectrum

[Page 3](3_correlation.md#from-noise-to-a-wave-between-two-stations) gave the correlation at the distance r as J₀(ωr/c). Bessel functions of different c are orthogonal: their product, weighted by r and integrated over distance, vanishes. So the correlations are multiplied by J₀ for a trial velocity c and summed over all distances. The sum is large only where c is the velocity of a wave in the data. This is the *frequency–Bessel transform* ([Wang et al. 2019](https://doi.org/10.1029/2018JB016595)):

```math
I(\omega,c) = \int C(r,\omega)\,J_0\!\left(\frac{\omega r}{c}\right) r\,\mathrm{d}r
```

J₀ contains waves travelling both away from the station and towards it. The second kind draws false ridges across the spectrum. The default of SWANT (`disp.fj_method: mfj`) keeps the outgoing wave only, with the Hankel function H₀⁽¹⁾ = J₀ + iY₀ ([Xi et al. 2021](https://doi.org/10.1093/gji/ggab008)):

```math
I(\omega,c) = \mathrm{Re}\int C_+(r,\omega)\;H_0^{(1)}\!\left(\frac{\omega r}{c}\right) r\,\mathrm{d}r, \qquad C_+(r,\omega)=\int_0^{\infty} C(r,\tau)\,e^{-i\omega\tau}\,\mathrm{d}\tau
```

C₊ is the spectrum of the positive lags of the symmetric correlation. A wave of velocity c₀ has the phase −ωr/c₀ in it, which the Hankel function cancels when c = c₀. The integral is a sum over the sorted distances of all pairs (trapezoidal rule). Negative values are side lobes of the Bessel function and are set to zero.

![F-J spectrum with fundamental and first higher mode](../figures/manual/zhang2022_fig7a.png)

*F-J spectrum of an array in a volcanic region. Dots: dispersion curves of a model fitted to the fundamental mode only (blue) and to the first two modes (cyan). Figure 7A (cropped) of [Zhang et al. (2022)](https://doi.org/10.3389/feart.2022.1008354), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

How to read it: at each frequency, a dark red patch marks a velocity at which waves cross the array. The long ridge from upper left to lower right is the fundamental mode. The ridge above it, starting near 0.33 Hz, is the first higher mode. The scattered patches at the upper right are noise.

## What limits the spectrum

- **At low frequency: the size of the array.** The ridge gets wider when the wavelength approaches the longest distance.
- **At high frequency: the spacing.** Distances sampled at steps of Δx represent only waves longer than 2Δx. Beyond that limit false ridges appear (*spatial aliasing*):

```math
f > \frac{c}{2\,\Delta x}
```

![Spatial aliasing for three spacings](../figures/manual/foti2018_fig7.png)

*Spectrum of the same waves recorded with a spacing of (a) 1 m, (b) 10 m and (c) 20 m. Black curves: the limit c = 2Δx f. To the right of them false ridges appear beside the true one. Figure 7 of [Foti et al. (2018)](https://doi.org/10.1007/s10518-017-0206-7), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

An irregular areal array has many different distances and is hardly affected. A line with equal spacing is, and the log gives the frequency at which aliasing starts.

Distant pairs count most in the integral because of the factor r. If the correlations show no waves beyond some distance, `disp.fj_max_distance_km` leaves those pairs out.

## Picking the curve

At each frequency the spectrum has several peaks. The peak on the fundamental mode is not always the highest. SWANT chooses one peak per frequency so that the peaks are high and the curve is smooth. With A the height of a peak relative to the highest one at its frequency and Δc the step in velocity to the next frequency (km/s), it maximizes

```math
\sum A \;-\; w\sum (\Delta c)^2, \qquad w = 10
```

over all possible paths (dynamic programming; `disp.fj_smoothness`, convention). The curve is then smoothed over period by a robust local fit.

When the curve follows the wrong ridge, give one or more points on the right one in `disp.fj_points`. The path is then led through them ([reference curve](../features/dispersion.md#reference-curve)).

The log warns in two cases: the strongest ridge is cut off by a limit of `data.velocity_range_kms`, or the reference passes through a part of the spectrum without a clear ridge. A reference on another ridge that is equally clear is not recognised. Check on the figure that the curve follows the slowest continuous ridge, because a reference on another mode spoils all later measurements.

The slope of the finished curve gives the reference group velocity, by the formula of [page 1](1_noise_and_surface_waves.md#two-speeds-phase-and-group).

## Local reference along a line

Along a line that crosses from a basin into hard rock, one curve does not fit both ends. SWANT therefore computes the spectrum in windows that move along it. Each window is four wavelengths long (`disp.fj_window_wavelengths`), so it narrows as the frequency rises, and holds at least 30 pairs. The reference of a pair is the average along its path,

```math
\frac{1}{c_{\mathrm{ref}}(f)} = \frac{1}{r}\int_A^B \frac{\mathrm{d}x}{c(x,f)}
```

`fj_reference_local.png` shows the references along the line and the spectra at six places. Each local ridge is followed from the velocity of the whole-array curve at its lowest frequency; `disp.fj_points` applies to the whole-array curve only. If the local curves begin on a wrong ridge, raise the lower end of `disp.fj_band_hz` to a frequency with a clear slow ridge.

Moving windows are usual in surface-wave work along lines ([Pasquet & Bodet 2017](https://doi.org/10.1190/geo2016-0625.1); [Vignoli et al. 2016](https://doi.org/10.1111/1365-2478.12256)).

## Moving subarrays for an areal array

Where the velocity changes strongly across an areal array, set `disp.fj_areal_window_wavelengths: 4.0` with `disp.reference: fj` (default `null`). Circular subarrays are centred on a regular grid, spaced about two station spacings apart. Their diameters are four wavelengths of the whole-array curve, enlarged to include at least ten stations. The spectrum uses correlations of pairs inside the circle, and the ridge is followed from the low-frequency whole-array curve. Where the aperture is smaller than a wavelength, too few stations have correlations, or the ridge is missing, the whole-array curve supplies the reference. The slownesses of the nodes are interpolated and averaged along each pair as above. The method works for Rayleigh and for Love waves.

Moving subarrays and frequency-dependent apertures are described by [Wang et al. (2020)](https://doi.org/10.1029/2019JB018416) and [Soergel et al. (2022)](https://doi.org/10.1093/gji/ggac349). This gives an approximate reference for measurement. It helps where the fundamental mode is the strongest ridge. Where the higher mode is as strong or stronger, as is common over soft sediment on bedrock, the curves of the subarrays can follow it too, and many pairs are then measured with a wrong number of cycles, with this option as without it. A weak ridge at long wavelengths can produce lateral variations that do not exist. In `fj_local_maps.png` open circles mark the nodes that use the whole-array curve.

## The reference from the ZR and RZ correlations

Over soft sediments the first higher mode can be stronger than the fundamental mode on the vertical component. Where the fundamental mode moves the ground in retrograde and the higher mode in prograde ellipses, the correlations of the vertical with the radial component separate them. With three components, `cc.horizontal_config` adds the ZR and RZ correlations and `disp.fj_correlations: ZR-RZ` takes the local references from their retrograde spectrum. It cannot be used where the fundamental mode itself is prograde, as under a very soft thick cover.

## A reference from elsewhere

The reference can also come from outside the data (`disp.reference`):

- `model`: the phase velocities of a Vs model, either 1-D or the 3-D result of a first inversion. Regional studies commonly start from a published model ([Bensen et al. 2007](https://doi.org/10.1111/j.1365-246X.2007.03374.x); [Lin et al. 2008](https://doi.org/10.1111/j.1365-246X.2008.03720.x)).
- `file`: a curve picked by hand or taken from another study.

A 3-D model from the first inversion is meant for one new measurement. Repeating this again and again would pull the data towards the model.

## Checks of the reference

### Group velocity

The group velocity does not suffer from the unknown cycle, because a packet can be followed by its arrival time. Integrated over frequency, it gives the shape of the phase curve. Only the starting value has to be known (Bensen et al. 2007, their equation 8). With the slownesses s<sub>c</sub> = 1/c and s<sub>u</sub> = 1/U,

```math
f\,s_c(f) = f_a\,s_c(f_a) + \int_{f_a}^{f} s_u(f')\,\mathrm{d}f'
```

The starting frequency f<sub>a</sub> is the lowest one measured. There the waves are longest, and a wrong cycle would change the velocity so much that it is easy to notice. `swant disp` compares this curve with the reference, writes both to `reference_check.csv`, and warns in the log when they differ by more than the errors allow.

### Two legs

For a station B between A and C, the phase travel time from A to C should equal the sum of those from A to B and from B to C. A wrong number of cycles breaks this rule by a whole cycle. `swant disp` takes the stations B within 1° of the line seen from both ends and writes the differences to `two_leg_check.csv`. It warns where 10 % or more of the values differ by more than half a cycle.

The percentage is not the share of wrong values, because errors of the two legs can cancel, for example when the whole reference is off. Only pairs with a station in between can be checked; the log gives their number. Few pairs of an areal array have one.

## Literature

- The F-J method: [Wang et al. (2019)](https://doi.org/10.1029/2018JB016595); the outgoing-wave form: [Xi et al. (2021)](https://doi.org/10.1093/gji/ggab008); program CC-FJpy: [Li et al. (2021)](https://doi.org/10.1785/0220210042)
- Why the group velocity cannot give the level of the phase velocity: [Boschi et al. (2013)](https://doi.org/10.1093/gji/ggs023)
