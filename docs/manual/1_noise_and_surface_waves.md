# 1. Noise and surface waves

[中文](1_noise_and_surface_waves.zh.md) | English

The ground is never at rest. Ocean waves, wind, traffic and machines shake it all the time, and most of this motion travels as surface waves. Their speed depends on the ground they pass through. Ambient noise tomography measures this speed between many pairs of stations and turns it into an image of the shear velocity Vs.

## Where the noise comes from

![Spectrogram of thirteen days of noise in a city](../figures/manual/diaz2017_fig2.jpg)

*Thirteen days of noise at a station in Barcelona. Red box: ocean waves. Blue box: traffic. Green boxes: underground trains. Dates in bold are weekends. Figure 2 of [Díaz et al. (2017)](https://doi.org/10.1038/s41598-017-15499-y), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

The frequency tells the source:

- **Below about 1 Hz: the ocean.** Ocean waves press on the sea floor day and night. The two strongest bands, the *microseisms*, lie near 0.07 Hz and 0.15 Hz. Regional studies use them.
- **Above about 1 Hz: people.** Traffic and industry are strong by day and weak at night and on weekends, as the blue box shows. Studies of the upper hundreds of metres use them.

## Rayleigh and Love waves

Surface waves stay near the surface and spread in two dimensions. Their amplitude falls as 1/√r with distance r, that of body waves as 1/r, so surface waves dominate far from the source. There are two types:

- **Rayleigh waves** move the ground up and down and along their direction of travel. They are measured on the vertical component.
- **Love waves** move the ground horizontally, across their direction of travel. They are measured on two horizontal components.

## Dispersion: each frequency has its own speed

A wave of frequency f and phase velocity c has the wavelength

```math
\lambda = \frac{c}{f}
```

![A longer wave reaches deeper and is faster](../figures/manual/foti2018_fig2.png)

*(a) Long waves reach deeper than short ones. (b, c) The same phase velocities against wavelength and against frequency. V<sub>A</sub> and V<sub>B</sub>: shear velocities of the upper and the lower layer. Figure 2 of [Foti et al. (2018)](https://doi.org/10.1007/s10518-017-0206-7), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

A short wave feels only the upper layer and travels at a speed close to that of this layer. A long wave reaches into the faster rock below and is faster. The speed therefore changes with frequency. This is *dispersion*, and the curve c(f) is a *dispersion curve*. It holds the information on depth.

## How deep a wave sees

![Sensitivity of Rayleigh and Love waves to Vs at depth](../figures/manual/kennedy2022_fig3.png)

*Change of the phase velocity c caused by a change of Vs at each depth, for eight frequencies. (a) Rayleigh waves. (b) Love waves. Figure 3 of [Kennedy et al. (2022)](https://doi.org/10.5194/se-13-1843-2022), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

These curves are *sensitivity kernels*. They show three things:

- The lower the frequency, the deeper the wave sees.
- Every frequency sees a range of depths, so neighbouring frequencies carry overlapping information.
- At the same frequency, Love waves see shallower than Rayleigh waves.

A useful rule places the measured velocity at a depth of about **λ/3** for Rayleigh waves ([Foti et al. 2018](https://doi.org/10.1007/s10518-017-0206-7)) and **λ/4** for Love waves ([Haney & Tsai 2020](https://doi.org/10.1190/geo2018-0882.1)). A wave of 1 Hz travelling at 1.5 km/s is 1.5 km long and tells about the ground near 0.5 km.

Vp and density also act on Rayleigh waves, but less than Vs. The program derives both from Vs ([page 6](6_inversion.md#forward-calculation)).

## Two speeds: phase and group

A *crest* of the wave moves with the phase velocity c. The *packet*, the energy, moves with the group velocity U. The two are linked by the slope of the dispersion curve:

```math
U = \frac{c}{1-\dfrac{\mathrm{d}\ln c}{\mathrm{d}\ln f}}
```

Where c falls with frequency, which is the usual case, U is smaller than c. The arrival time of the packet gives U. The phase gives c, more precisely, but only up to a whole number of cycles. [Pages 4](4_array_spectrum.md) and [5](5_dispersion.md) show how this number is found.

## Modes

For one frequency several speeds are possible, as a string has several tones. The slowest is the *fundamental mode*, the others are *higher modes*. SWANT measures the fundamental mode. Where soft layers lie on hard rock, a higher mode can be as strong, and the array spectrum of [page 4](4_array_spectrum.md) shows both.

## In the figures of the program

`swant clean` draws the spectrograms of the stations with the lowest, the middle and the highest noise level. Look for the two sources above: bands that stay through day and night, and bands that follow working hours. Thin horizontal lines at one frequency come from machines. The band with steady energy is the one to use in the next steps.

## Literature

- Overview of noise sources: [Bonnefoy-Claudet et al. (2006)](https://doi.org/10.1016/j.earscirev.2006.07.004); ocean sources: [Ardhuin et al. (2011)](https://doi.org/10.1029/2011JC006952)
- Surface waves and how to analyse them: [Foti et al. (2018)](https://doi.org/10.1007/s10518-017-0206-7)
- First tomography with noise: [Shapiro et al. (2005)](https://doi.org/10.1126/science.1108339)
