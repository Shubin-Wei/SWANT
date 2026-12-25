# 4. Uneven noise, and sources inside the array

[中文](4_uneven_noise.zh.md) | English

After this page you know how much it matters that real noise is stronger from some directions, and why a source inside the array is a different and worse case.

## Noise from far away, stronger on one side

[Page 1](1_noise_to_waves.md) assumed noise from all sides alike. Real noise is not like that: the coast lies on one side, the city on the other, and the seasons change it (Stehly et al. 2006).

The first effect is easy to see. The wave from A to B is made by the sources behind A, the wave from B to A by those behind B. If one side is stronger, one half of the correlation is higher than the other. A different *height* does no harm, because velocities are read from times.

The second effect is on the *time*. The travel time comes out right because the sources near the line of the stations act together, with a known advance. If the noise energy changes with direction within this zone, the balance shifts, and so does the arrival.

![Noise energy by direction, and the error of the velocity](figures/4_noise_from_one_side.png)

*Computed for paths of 4 wavelengths. (a) Noise energy that varies smoothly, 4.5 times stronger from the east; (b) 80 % of the energy from a sector of 45°. (c) Error of the phase velocity measured by SWANT, against the azimuth of the path; missing points: no value accepted. Script: `docs/scripts/basics_4_uneven_noise.py`.*

- **Smooth variation hardly matters.** With the noise of (a) the error stays below 0.1 %, although the energy differs by a factor of 4.5. This is why noise tomography works at all in the real world.
- **A strong and narrow beam matters.** With the noise of (b) paths *along* the beam are off by about 1 % or less. Paths *beside* it are off by up to 10 % and more: no strong source lies near their line, so the beam itself is recorded. It crosses the path at an angle and seems too fast. Where the error passes half a period, the number of cycles jumps ([page 3](3_phase_and_group.md)) and the sign turns round.

The error also depends on the length of the path. For smooth variation it falls with the square of the length in wavelengths (Weaver et al. 2009; Froment et al. 2010): the shortest paths suffer most.

Longer recording does not cure this. More days reduce the chance part of the correlation, but the noise still comes from the same side, unless the seasons change it.

**How to notice it.** With an areal array the direction of the noise can be measured from the correlations (*beamforming*). Velocities that change with the azimuth of the path are the other sign; true anisotropy of the rock looks similar, so the two must be told apart by the noise direction. A line of stations cannot tell where the noise comes from.

## A source inside or beside the array

A factory, a road or a waterfall between the stations is another matter. Its waves are not plane waves passing over the array. They start at one point and reach station A after the distance r_A and station B after r_B. The correlation then holds an arrival at

```math
t = \frac{|r_B - r_A|}{U}
```

with U the group velocity. This is the true travel time only if the source lies on the extension of the line A–B. For every other position the difference of the distances is smaller than the distance of the stations, and the arrival is **too early**.

![Correlations without and with a source inside the array](figures/4_source_inside.png)

*Correlations of all pairs of 13 stations, sorted by distance. (a) Distant noise only; (b) with a source in the array that makes 15 % of the recorded energy. Dashed: the wave between the stations; dots: where the wave of the source is expected. Same script.*

In (b) the wave between the stations is still there, but nearly every pair has a second, earlier arrival. Three things are typical:

- the early arrivals follow no common velocity: they are scattered over the area before the true wave;
- they stay however many days are stacked, because the source is always at the same place;
- no weighting by direction removes them, because the source has no single direction for the whole array.

If the false arrival is well apart from the true one, the measurement can pass it by. If they overlap, the velocity is wrong, usually too fast.

**What can be done.** Locate the source, and see which paths it affects. Leave out times when it is active, if there are such times. When planning, keep away from strong machines, or place the array so that they lie outside.

## Try it

The arrival time in the correlation of two stations 5 km apart (true velocity 2 km/s), for one source at different places:

```python
import numpy as np

a, b = np.array([-2.5, 0]), np.array([2.5, 0])  # two stations 5 km apart, on an east-west line
c = 2.0  # true velocity (km/s)
sources = {
    "far, in line with the stations": (-500, 0),
    "far, 20 degrees off the line": (-500 * np.cos(np.radians(20)), 500 * np.sin(np.radians(20))),
    "far, 45 degrees off the line": (-500 * np.cos(np.radians(45)), 500 * np.sin(np.radians(45))),
    "near, 1 km outside, in line": (-3.5, 0),
    "between the stations, off centre": (-1, 0.5),
    "halfway between them": (0, 1),
}
for name, at in sources.items():
    lag = abs(np.hypot(*(b - at)) - np.hypot(*(a - at))) / c
    speed = 5 / lag if lag > 1e-6 else np.inf
    print("%-33s arrives at %.2f s: looks like %.2f km/s" % (name, lag, speed))
```

```text
far, in line with the stations    arrives at 2.50 s: looks like 2.00 km/s
far, 20 degrees off the line      arrives at 2.35 s: looks like 2.13 km/s
far, 45 degrees off the line      arrives at 1.77 s: looks like 2.83 km/s
near, 1 km outside, in line       arrives at 2.50 s: looks like 2.00 km/s
between the stations, off centre  arrives at 0.98 s: looks like 5.12 km/s
halfway between them              arrives at 0.00 s: looks like inf km/s
```

A source far off the line gives a false velocity too. With noise from all sides these contributions cancel; a source that stands alone has nothing to cancel it.

## In SWANT

- Direction of the noise, how it is measured: [Methods 3](../methods/3_correlation.md); the optional correction of the phase velocities: [Methods 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only)
- Searching for sources in or beside the array: [Methods 3b](../methods/3b_noise_sources.md)
- What is not corrected, with numbers: [Limits](../methods/8_limits.md)
- Next: [5. From dispersion to Vs](5_dispersion_to_vs.md)

## Literature

- Stehly et al. (2006), where the noise comes from through the year: [doi:10.1029/2005JB004237](https://doi.org/10.1029/2005JB004237)
- Tsai (2009), travel times from uneven noise: [doi:10.1111/j.1365-246X.2009.04239.x](https://doi.org/10.1111/j.1365-246X.2009.04239.x)
- Weaver et al. (2009) and Froment et al. (2010), the size of the error: [doi:10.1121/1.3203359](https://doi.org/10.1121/1.3203359), [doi:10.1190/1.3483102](https://doi.org/10.1190/1.3483102)
- Yao & van der Hilst (2009), measuring the noise energy and correcting for it: [doi:10.1111/j.1365-246X.2009.04329.x](https://doi.org/10.1111/j.1365-246X.2009.04329.x)
- Zhang et al. (2022), sources near the array: [doi:10.1016/j.jappgeo.2022.104755](https://doi.org/10.1016/j.jappgeo.2022.104755)

Full entries: [References](../references.md).
