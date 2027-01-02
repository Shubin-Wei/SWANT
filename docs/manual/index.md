# Methods

[中文](index.zh.md) | English

The principles and formulas that SWANT uses, with their sources: one page for each step of the program. How to run the steps and read their figures is in the [tutorials](../tutorials/regional.md).

| Page | Step | Question |
|---|---|---|
| [1. Noise and surface waves](1_noise_and_surface_waves.md) | | What is in the noise, and what do surface waves tell about depth? |
| [2. Cleaning the records](2_cleaning.md) | `swant clean` | How do records of different stations become comparable? |
| [3. Cross-correlation and noise sources](3_correlation.md) | `swant cc`, `swant sources` | How does noise turn into a wave between two stations? |
| [4. Array spectrum and reference curve](4_array_spectrum.md) | `swant disp` | How fast are the waves on average? |
| [5. Phase and group velocity of a pair](5_dispersion.md) | `swant disp` | How fast are they between two given stations? |
| [6. Inversion for Vs](6_inversion.md) | `swant inv`, `swant maps`, `swant twostep`, `swant joint`, `swant azimuthal` | Which ground explains all these velocities? |
| [7. Resolution and errors](7_resolution.md) | `swant checker`, `swant resolution` | Which parts of the image can be interpreted? |
| [8. Designing an array](8_array_design.md) | | How wide, how dense, and how many days? |

Pages 1, 3 and 5 are an introduction to the subject. Page 8 helps to plan a deployment. What the results rest on, and how to recognise a departure from it, is listed under [Assumptions](../limits.md).

```{toctree}
:hidden:

1_noise_and_surface_waves
2_cleaning
3_correlation
4_array_spectrum
5_dispersion
6_inversion
7_resolution
8_array_design
../limits
../references
```

## Symbols

| Symbol | Meaning | Unit |
|---|---|---|
| f, T = 1/f, ω = 2πf | frequency, period, angular frequency | Hz, s, rad/s |
| c, U | phase velocity, group velocity | km/s |
| λ = c/f, k = 2π/λ = ω/c | wavelength, wavenumber | km, rad/km |
| r | distance between two stations | km |
| τ | lag time of a correlation | s |
| Vs, Vp, ρ | velocity of shear waves, velocity of compressional waves, density | km/s, km/s, g/cm³ |
| J₀, H₀ | Bessel and Hankel functions of order zero | |

Names such as `cc.segment_s` are settings, explained in [Parameters](../parameters.md). A value marked *convention* is a practical choice that does not follow from theory. All papers cited are listed in the [References](../references.md).
