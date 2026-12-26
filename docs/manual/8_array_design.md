# 8. Designing an array

[中文](8_array_design.zh.md) | English

Before going to the field, three choices have to be made. Each sets one limit of the image.

| You choose | It decides | Rule |
|---|---|---|
| **Aperture**: the longest distance between two stations | the greatest depth | depth ≈ one sixth of the longest distance |
| **Spacing** between neighbours | the smallest structure, and the shallowest depth | not much larger than the structures you look for |
| **Days** of recording | the quality of the correlations | twice the quality takes four times the time |

Start from the target, its depth and its size, and derive the rest.

![What aperture, spacing and recording time decide](../figures/manual/array_design.svg)

*(a) Share of the station pairs at least two wavelengths long, against a third of the wavelength, for square arrays of 49 stations that are 3, 6 and 12 km wide. (b) Amplitude recovered of checkerboards of different size for three station spacings; array 12 km wide, straight rays, errors of 1 %. (c) Signal-to-noise ratio of correlations of random noise against recording time.*

## Aperture: how deep

A phase velocity needs a path of about two wavelengths ([page 5](5_dispersion.md#errors-and-quality-control)), and a wave tells about a depth of about a third of its wavelength ([page 1](1_noise_and_surface_waves.md#how-deep-a-wave-sees)). With r<sub>max</sub> the longest distance,

```math
\lambda_{\max} \approx \frac{r_{\max}}{2}, \qquad z_{\max} \approx \frac{\lambda_{\max}}{3} \approx \frac{r_{\max}}{6}
```

Only a few pairs are that long, and few paths make a poor image. In (a), the array 12 km wide has a longest distance of 14.5 km. A tenth of its pairs reach a depth of 1.7 km, which is r<sub>max</sub>/8. For a target at 2 km, plan an aperture of 15 to 20 km.

## Spacing: how small, and how shallow

In (b), patterns twice as large as the spacing return almost completely. At half the spacing, about half of the amplitude is left. The wavelength sets a second limit: structures smaller than about one wavelength come out too weak ([page 7](7_resolution.md#checkerboards)). The coarser of the two limits holds. Closer stations therefore do not sharpen the deep part, because the waves that reach it are long.

The shallow part needs close stations for another reason. It is seen by high frequencies, which fade within a few wavelengths, and only close pairs record them.

With a fixed number of stations, a large aperture means a wide spacing. Two habits help:

- **Mix the distances.** Irregular positions give many different distances and directions. A regular grid repeats a few.
- **Prefer an area to a line.** An areal array shows where the noise comes from and has crossing paths. A line needs fewer stations for one section, but noise from the side cannot be recognised.

## Recording time: how clear

The wave adds up with time, while random noise grows only with the square root. The signal-to-noise ratio is therefore proportional to the square root of the recording time t ([Sabra et al. 2005](https://doi.org/10.1121/1.2109059); [Weaver & Lobkis 2005](https://doi.org/10.1121/1.1898683)):

```math
\mathrm{SNR} \propto \sqrt{t}
```

The figure (c) shows this for ideal noise. How many days a real site needs depends on the strength of its noise, on the losses in the ground and on local disturbances. Longer paths and higher frequencies take longer. Two published examples:

- 5200 stations about 100 m apart in a city: **three weeks** for Rayleigh waves of 0.5–4 Hz, which see the top kilometre ([Lin et al. 2013](https://doi.org/10.1190/geo2012-0453.1)).
- A regional network in California: **one month** for waves of 7.5 and 15 s ([Shapiro et al. 2005](https://doi.org/10.1126/science.1108339)).

Correlate the first days while the array is still running. If the waves are clear at the longest distances you need, the time is enough. Record whole days, better whole weeks, because man-made noise follows working hours.

## Instruments

- **Sampling rate:** at least 2.5 times the highest frequency you need ([page 2](2_cleaning.md#fewer-samples)).
- **Lowest frequency:** the sensor has to respond there. A geophone with a corner of 5 Hz records waves of 0.3 Hz only weakly.
- **Type:** the same at all stations, or else with response files.
- **Love waves:** three components, with the azimuth of each sensor measured.

## Try it

Replace `xy` by the planned positions, and give the range of velocities expected:

```python
import numpy as np

rng = np.random.default_rng(0)
xy = rng.uniform(0, 10, (50, 2))  # your stations: east and north (km)
slow, fast = 0.7, 3.2  # slowest and fastest phase velocity expected (km/s)

i, j = np.triu_indices(len(xy), 1)
r = np.hypot(*(xy[i] - xy[j]).T)
nearest = np.median([np.sort(np.hypot(*(xy - p).T))[1] for p in xy])
low, high = 2 * fast / r.max(), 2 * fast / nearest
print("longest pair %.1f km, neighbours %.2f km apart" % (r.max(), nearest))
print("two wavelengths fit from %.2f Hz (longest pair) and from %.1f Hz (neighbours)" % (low, high))
for f in (0.5, 1, 2, 4):
    for c in (slow, fast):
        pairs = np.sum(r >= 2 * c / f)
        print("%.1f Hz, %.1f km/s: depth about %.2f km, %4d pairs" % (f, c, c / f / 3, pairs))
```

```text
longest pair 13.6 km, neighbours 0.75 km apart
two wavelengths fit from 0.47 Hz (longest pair) and from 8.6 Hz (neighbours)
0.5 Hz, 0.7 km/s: depth about 0.47 km, 1018 pairs
0.5 Hz, 3.2 km/s: depth about 2.13 km,    4 pairs
1.0 Hz, 0.7 km/s: depth about 0.23 km, 1160 pairs
1.0 Hz, 3.2 km/s: depth about 1.07 km,  447 pairs
2.0 Hz, 0.7 km/s: depth about 0.12 km, 1213 pairs
2.0 Hz, 3.2 km/s: depth about 0.53 km,  962 pairs
4.0 Hz, 0.7 km/s: depth about 0.06 km, 1220 pairs
4.0 Hz, 3.2 km/s: depth about 0.27 km, 1145 pairs
```

The velocity matters as much as the array. At 0.5 Hz nearly all pairs are long enough in slow ground (0.7 km/s), and only 4 in fast ground (3.2 km/s). Plan with the velocity expected at the depth of the target. The number of pairs is an upper limit, since some pairs will not give a clear wave.

[How init chooses](../init_rules.md) explains how `swant init` derives the frequency band and other settings from the positions of the stations.

## Literature

- Shortest usable paths: [Luo et al. (2015)](https://doi.org/10.1093/gji/ggv043)
- A dense array: [Lin et al. (2013)](https://doi.org/10.1190/geo2012-0453.1); a regional network: [Shapiro et al. (2005)](https://doi.org/10.1126/science.1108339)
