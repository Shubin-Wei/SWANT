# 3. Phase and group velocity

[中文](3_phase_and_group.zh.md) | English

After this page you know the two velocities of a surface wave, why the phase velocity needs a rough value to start from, and what goes wrong when that value is poor.

## Two velocities in one wave

Filter a surface wave to a narrow band around one frequency. What remains is a **packet**: some oscillations under a smooth envelope. The next figure shows such a packet around 1 Hz at growing distances.

![A wave packet and one of its crests](figures/3_packet_and_crest.png)

*A packet around 1 Hz in the ground of [page 2](2_surface_waves.md). Circles: the middle of the packet; diamonds: one and the same crest. Script: `docs/scripts/basics_3_phase_group.py`.*

Follow the diamonds. At 2 km the crest is behind the middle of the packet, at 10 km it is ahead: the crest moves through the packet.

- The **group velocity U** is the speed of the packet. The energy travels with it.
- The **phase velocity c** is the speed of a crest.

In ground whose speed decreases with frequency, as here, c is larger than U. Without dispersion the two are equal.

Both are measured from the same correlation. For U one reads the time at which the envelope is largest: U = distance / time. The envelope is broad, so its top is known only roughly. For c one reads the *phase*, the position within the oscillation. This is much finer: in the synthetic tests of SWANT the typical error of c is a few tenths of a percent or less, that of U about one percent ([Accuracy](../methods/9_accuracy.md)). Phase velocities also reach a little deeper at the same frequency. This is why most studies rely on c.

## The price: the number of cycles

A phase is like the minute hand of a clock. It tells the minutes exactly, but not the hour. The phase of a wave tells the travel time up to a whole number of periods:

```math
t = t_{\mathrm{phase}} + \frac{N}{f}, \qquad c = \frac{r}{t}
```

Here t is the travel time of the crest, t_phase the part of it that the phase gives, f the frequency, r the distance of the stations and N an unknown whole number, the **number of cycles**. Every N gives a possible velocity:

![Velocities allowed by one phase](figures/3_number_of_cycles.png)

*One pair, 8 km apart. All points of one frequency come from the same measured phase, each with another number of cycles. Same script.*

- **At low frequency the choices lie far apart.** At 0.5 Hz the neighbours of the right curve (blue) are at about 1.2 and 3 km/s. Rough knowledge is enough to choose.
- **At high frequency they crowd together.** Neighbours differ by about one wavelength divided by the distance, here 5 % at 2 Hz. The reference in the figure is 6 % too fast; at 2 Hz it lies closer to a wrong curve than to the right one.

The way out is to choose N **at the lowest frequency** that can be measured, and to follow the curve upwards from there. The travel time of the packet, which has no such ambiguity, tells how the phase must continue from one frequency to the next.

## Where the rough value comes from

This rough velocity is the **reference curve**. The group velocity cannot replace it: it fixes the *shape* of the phase-velocity curve, but not its *level* ([Methods 1](../methods/1_principle.md)). Three sources are common:

1. a velocity model or published maps, usual in regional studies;
2. a curve known for the area;
3. the array itself. All pairs together are tested for many trial velocities, and at the right one their waves add up. The picture of this is a *dispersion spectrum*; SWANT makes it with the frequency–Bessel (F-J) transform.

How good must it be? The error of the travel time must stay below half a period. On a path of n wavelengths the reference may therefore be wrong by at most 1/(2n): 10 % on 5 wavelengths, 5 % on 10. Short paths and low frequencies forgive more.

Paths should not be too short either. SWANT asks for two wavelengths for c, and three for U, because closer to the source the wave has not separated from the other parts of the correlation.

## Try it

One pair and an exact correlation. The program gets the right group velocity, and a reference that is off by a factor:

```python
import numpy as np
from scipy.special import j0
from swant import api

depth = [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5]
vs = [0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2]
grid = np.geomspace(0.1, 10, 60)
c = lambda f: np.interp(f, grid, api.phase_velocity(depth, vs, 1 / grid))

fs, n, r = 20, 4001, 8.0  # Hz, samples, distance of the two stations (km)
f = np.fft.rfftfreq(n, 1 / fs)
spectrum = j0(2 * np.pi * f * r / c(np.maximum(f, 0.1)))  # correlation in uniform noise
ccf = np.fft.fftshift(np.fft.irfft(spectrum, n))

freqs = np.array([0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.2, 1.4, 1.6, 1.8, 2])
u = api.group_velocity(depth, vs, 1 / freqs)
print("true            ", c(freqs).round(2))
for factor in (1.1, 0.9, 1.4, 0.7):
    m = api.measure_dispersion(ccf, fs, r, freqs, factor * c(freqs), u)
    print("reference x %.1f " % factor, m.c.round(2))
```

```text
true             [1.76 1.57 1.41 1.29 1.19 1.11 1.   0.92 0.86 0.82 0.79]
reference x 1.1  [1.73 1.55 1.4  1.29 1.19 1.11 1.   0.92 0.86 0.82 0.79]
reference x 0.9  [1.73 1.55 1.41 1.29 1.19 1.11 1.   0.92 0.86 0.82 0.79]
reference x 1.4  [ nan 2.31 1.88 1.61 1.42 1.29 1.11 1.   0.93 0.87 0.83]
reference x 0.7  [1.21 1.17 1.12 1.07 1.02 0.98 0.9  0.85 0.81 0.78 0.75]
```

With 10 % of error the reference does its work, and the result does not depend on it. With 30 or 40 % the number of cycles is wrong by one. Note how the wrong curves look: smooth, reasonable and close to the truth at high frequency. Nothing in one curve shows the mistake. What shows it is the comparison with the other pairs, or a jump in the map.

## In SWANT

- The reference, F-J spectra and the check against the group velocities: [Methods 4](../methods/4_reference.md)
- Every step of the measurement: [Methods 5](../methods/5_dispersion.md)
- Looking at the reference, the most important check of all: [Tutorial 3](../tutorial/3_dispersion.md)
- Next: [4. Uneven noise](4_uneven_noise.md)

## Literature

- Bensen et al. (2007), the standard processing, with the number of cycles in section 4.2: [doi:10.1111/j.1365-246X.2007.03374.x](https://doi.org/10.1111/j.1365-246X.2007.03374.x)
- Lin et al. (2008), phase velocities from noise: [doi:10.1111/j.1365-246X.2008.03720.x](https://doi.org/10.1111/j.1365-246X.2008.03720.x)
- Boschi et al. (2013), measuring phase velocity on two stations: [doi:10.1093/gji/ggs023](https://doi.org/10.1093/gji/ggs023)
- Wang et al. (2019), F-J spectra of an array: [doi:10.1029/2018JB016595](https://doi.org/10.1029/2018JB016595)
- Luo et al. (2015), how short a path may be: [doi:10.1093/gji/ggv043](https://doi.org/10.1093/gji/ggv043)

Full entries: [References](../references.md).
