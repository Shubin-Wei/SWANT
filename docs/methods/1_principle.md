# 1. Why correlations of noise give surface waves

[中文](1_principle.zh.md) | English

**What it is.** Correlating the noise recorded at two stations turns one of them into a virtual source: the correlation contains the surface wave that travels between the two. This page gives the relation used by all later steps and the conditions under which it holds.

**What to look at.** `2_cc/figures/ccf_sections.png`: arrivals that move away from zero lag as the distance grows. `2_cc/figures/noise_direction.png` (areal arrays): a surface-wave ring that is evenly filled means that the noise is close to the ideal case; a ring filled on one side means a possible bias of the velocities.

## Correlation and Green's function

If the noise field is diffuse (sources distributed evenly around the stations, or enough scattering), the time derivative of the cross-correlation of the records at two stations A and B is proportional to the Green's function between them and its time reverse (Snieder 2004; Wapenaar 2004; Wapenaar et al. 2010):

```math
\frac{\mathrm{d}C_{AB}(\tau)}{\mathrm{d}\tau} \propto -G(\mathbf{x}_B,\mathbf{x}_A,\tau) + G(\mathbf{x}_B,\mathbf{x}_A,-\tau)
```

Sources in line with the two stations (the stationary-phase zones) add up coherently; other sources cancel out in the stack. Sources at the surface excite mainly surface waves, which spread over a surface (amplitude ∝ 1/√r) and dominate the correlations of vertical records: SWANT aims to measure their fundamental Rayleigh mode, and higher modes can also contribute.

In a laterally uniform medium with phase velocity c(ω) the spectrum of the correlation of two stations r apart is (Aki 1957; Tsai & Moschetti 2010)

```math
C(r,\omega) \propto J_0\left(\frac{\omega r}{c(\omega)}\right)
```

SWANT uses this relation twice: for the array F-J spectrum ([section 4](4_reference.md)) and for the phase of two-station measurements, whose far-field form is J₀(x) ≈ √(2/πx) cos(x − π/4) ([section 5](5_dispersion.md)).

## Why the phase velocity needs a rough velocity first

Phase is like the hand of a clock: it shows the position, not the number of turns made. Over 10 km at 1 Hz, travel times of 4.0 s and 5.0 s give the same phase, although the velocities are 2.5 and 2.0 km/s. A rough phase velocity is therefore needed to choose the number of cycles.

The group velocity has no such ambiguity: it comes from the arrival time of the wave packet, and can be measured without a precise velocity. It then helps with the phase velocity in two ways: it tells at which time to read the phase, and it fixes the *shape* of the phase-velocity curve. It does not fix its *level*. With the slownesses s_c = 1/c and s_u = 1/U (Bensen et al. 2007, section 4.2, eq. 8),

```math
s_c(\omega) = \frac{1}{\omega}\left[\int_{\omega_n}^{\omega} s_u(\omega')\,\mathrm{d}\omega' + \omega_n\,s_c(\omega_n)\right]
```

so the phase velocity has to be known at one frequency ω_n, the anchor; the group velocity alone does not determine it ([Boschi et al. 2013](https://doi.org/10.1093/gji/ggs023)). An error of the anchor slowness is carried on, reduced by the factor ω_n/ω.

**Where the anchor comes from.** At low frequency the wavelength is long and a cycle too many or too few changes the velocity a lot (about the wavelength divided by the path length), so a wrong count is easy to tell. The count is therefore set at the lowest frequency measured and followed upwards. Regional studies take the velocity there from a global model or from earlier phase-velocity maps (Bensen et al. 2007; Lin et al. 2008). A dense array can supply it itself: the F-J spectrum scans the phase velocity over all pairs together and gives the average curve, given only the range of velocities to search ([section 4](4_reference.md)). SWANT takes this curve as the reference, then measures the group and phase velocities of every pair ([section 5](5_dispersion.md)). If low frequencies are missing, the count has less to rest on.

## When it holds

Uneven noise sources bias the travel times (Tsai 2009); by default SWANT does not correct this, and the result holds where the noise is close to isotropic ([section 5](5_dispersion.md) has the correction of areal arrays, `disp.direction_correction`). `2_cc/figures/noise_direction.png` shows how uneven the noise of the array is ([section 3](3_correlation.md)).

Higher modes can be stronger than the fundamental mode where soft layers lie on hard rock; the reference curve has to be checked for that ([section 4](4_reference.md)).
