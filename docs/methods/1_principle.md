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

## When it holds

Uneven noise sources bias the travel times (Tsai 2009); by default SWANT does not correct this, and the result holds where the noise is close to isotropic ([section 5](5_dispersion.md) has the correction of areal arrays, `disp.direction_correction`). `2_cc/figures/noise_direction.png` shows how uneven the noise of the array is ([section 3](3_correlation.md)).

Higher modes can be stronger than the fundamental mode where soft layers lie on hard rock; the reference curve has to be checked for that ([section 4](4_reference.md)).
