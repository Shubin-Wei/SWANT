# 2. Surface waves and depth

[中文](2_surface_waves.zh.md) | English

After this page you know why the speed of a surface wave changes with its frequency, how this tells the velocity at depth, and in what Rayleigh and Love waves differ.

## Low frequencies look deeper

A surface wave travels along the ground, and its motion dies out downwards. How far down it reaches depends on the **wavelength**, the distance from crest to crest: wavelength = speed / frequency. A wave of low frequency is long and reaches deep; a wave of high frequency is short and stays near the surface.

![Depth sensitivity of Rayleigh waves](figures/2_depth_sensitivity.png)

*(a) The ground used on these pages, soft at the top. (b) How strongly the speed of the Rayleigh wave reacts to the S velocity (Vs) at each depth, for three frequencies. Triangles: a third of the wavelength. Script: `docs/scripts/basics_2_surface_waves.py`.*

In this ground:

- the curves peak at about **a third of the wavelength**. This is the rule of thumb for "the depth that a frequency sees";
- half of the sensitivity lies above a depth of about 0.3 wavelengths, 90 % above about 0.6. In the six models of [Methods 6](../methods/6_inversion.md#love-waves) the two numbers are 0.33–0.37 and 0.60–0.66;
- the curves are wide. One frequency gives no velocity *at* a depth, but an average over a range of depths.

The rule holds for the fundamental mode, the simplest form of the wave. It gives the scale and does not replace the inversion.

## Dispersion

In most places deep ground is stiffer and faster than shallow ground. A low frequency feels the fast deep part and travels fast; a high frequency feels only the slow top. A speed that depends on the frequency is called **dispersion**.

![Dispersion curves](figures/2_dispersion.png)

*Dispersion of the fundamental mode for the same ground. Solid: phase velocity, dashed: group velocity ([page 3](3_phase_and_group.md)). Same script.*

This is what makes surface waves useful. Measuring the speed at many frequencies is measuring averages over many depth ranges, and from these the velocity at depth can be worked out ([page 5](5_dispersion_to_vs.md)). In a uniform ground there would be no dispersion, and the curve would be flat.

Of the properties of the ground, the speed depends most on **Vs**. The velocity of P waves and the density matter less, so surface-wave studies give Vs and take the others from relations between them. For frequencies above 5 Hz, Xia et al. (1999) found Vs to be the strongest influence, followed by the thickness of the layers.

## Rayleigh and Love waves

There are two kinds of surface waves:

| | Rayleigh wave | Love wave |
|---|---|---|
| The ground moves | up and down, and along the path | sideways, across the path |
| Recorded on | the vertical component is enough | the two horizontal components, turned to the path |
| Feels | Vs, and more weakly Vp and density | Vs and density, not Vp |
| Depth, half of the sensitivity (this ground) | above 0.3 wavelengths | above 0.15 wavelengths |
| Exists | always | only where slower ground lies over faster ground |

At one frequency the Love wave is therefore the shallower probe. Most noise studies begin with Rayleigh waves: one vertical sensor is enough, and no sensor has to be oriented.

The two waves also shake the ground in different directions. Rayleigh waves feel mainly the velocity of vertically polarised S waves (Vsv), Love waves mainly that of horizontally polarised ones (Vsh). Where the two differ, as in finely layered rock, the ground is *radially anisotropic*, and both waves are needed to see it.

## Higher modes

A guitar string can vibrate in its fundamental tone and in overtones. Surface waves too can travel in several forms at one frequency, called **modes**, each with its own speed. Higher modes are faster and reach deeper. With soft ground over hard rock a higher mode can be stronger than the fundamental one. If it is taken for the fundamental mode, the model becomes too fast. This is why the reference curve must be looked at before anything is inverted ([page 3](3_phase_and_group.md)).

## Try it

The dispersion of the ground of the figures, the depth each frequency sees, and what happens when only the ground below 1 km becomes 10 % faster:

```python
import numpy as np
from swant import api

depth = [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5]  # km
vs = [0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2]  # km/s
f = np.array([0.3, 0.5, 1, 2, 5])  # Hz
c = api.phase_velocity(depth, vs, 1 / f)
print("frequency (Hz)      ", f)
print("phase velocity (km/s)", c.round(2))
print("wavelength (km)     ", (c / f).round(2))
print("1/3 wavelength (km) ", (c / f / 3).round(2))

faster = np.array(vs) * np.where(np.array(depth) >= 1, 1.1, 1)  # 10 % faster from 1 km down
print("change of c (%)     ", (100 * (api.phase_velocity(depth, faster, 1 / f) / c - 1)).round(1))
print("Love wave (km/s)    ", api.phase_velocity(depth, vs, 1 / f, wave="love").round(2))
```

```text
frequency (Hz)       [0.3 0.5 1.  2.  5. ]
phase velocity (km/s) [2.24 1.76 1.11 0.79 0.65]
wavelength (km)      [7.46 3.52 1.11 0.39 0.13]
1/3 wavelength (km)  [2.49 1.17 0.37 0.13 0.04]
change of c (%)      [10.2 10.3  0.5  0.   0. ]
Love wave (km/s)     [1.88 1.29 0.92 0.76 0.68]
```

The change at depth moves the low frequencies by 10 % and leaves those of 2 Hz and more as they were.

## In SWANT

- The forward calculation, its sources and checks: [Methods 6](../methods/6_inversion.md)
- Love waves, horizontal components: [Methods 5b](../methods/5b_love_waves.md); both waves together: [Methods 6b](../methods/6b_joint_inversion.md)
- Where higher modes do harm: [Limits](../methods/8_limits.md#higher-modes)
- Next: [3. Phase and group velocity](3_phase_and_group.md)

## Literature

- Aki & Richards (2002), *Quantitative Seismology*, chapter 7: the theory of surface waves
- Xia et al. (1999), what the dispersion curve depends on: [doi:10.1190/1.1444578](https://doi.org/10.1190/1.1444578)
- Haney & Tsai (2017), Rayleigh waves, depth sensitivity and inversion, with code: [doi:10.1190/geo2016-0397.1](https://doi.org/10.1190/geo2016-0397.1); (2020), the same for Love waves: [doi:10.1190/geo2018-0882.1](https://doi.org/10.1190/geo2018-0882.1)
- Foti et al. (2018), guidelines for practice: [doi:10.1007/s10518-017-0206-7](https://doi.org/10.1007/s10518-017-0206-7)

Full entries: [References](../references.md).
