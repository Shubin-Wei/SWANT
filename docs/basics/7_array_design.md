# 7. Designing an array

[中文](7_array_design.zh.md) | English

After this page you can estimate, before going to the field, what the size of the array, the spacing of the stations and the days of recording will allow you to see.

## Three choices, three limits

| You choose | It decides | Rule of thumb |
|---|---|---|
| **Aperture**, the longest distance between two stations | the longest wavelength, and so the **greatest depth** | the longest wavelength is half of the longest distance; the depth is a third of the wavelength |
| **Spacing** of neighbouring stations | the **smallest structure**, and how well the shallow part is seen | not much larger than the structures you look for |
| **Days** of recording | the **quality** of the correlations | twice the signal-to-noise ratio takes four times the time |

Start from the target: how deep it is, and how large. The rest follows.

## Aperture: how deep

A phase velocity needs a path of about two wavelengths ([page 3](3_phase_and_group.md)), and a wave sees about a third of its wavelength deep ([page 2](2_surface_waves.md)). Together, the depth reached is about **a sixth of the longest distance**. Only a few pairs are that long, however, and few paths make a poor image.

![What aperture and spacing decide](figures/7_aperture_and_spacing.png)

*(a) Share of the station pairs that hold two wavelengths, against a third of the wavelength, for square arrays of 49 stations. (b) Amplitude recovered of checkerboards of different size, array 12 km wide, straight paths, errors of 1 %. Script: `docs/scripts/basics_7_array.py`.*

In (a), an array 12 km wide has a longest distance of 14.5 km. A tenth of its pairs reaches a depth of 1.7 km, about an eighth of the longest distance. For a target at 2 km depth, plan an aperture of 15 to 20 km.

Some studies use pairs down to one wavelength (Luo et al. 2015). This gains depth, at the price of more uncertain values.

## Spacing: how small, and how shallow

In (b), patterns somewhat larger than the spacing return almost whole. When the squares are half as large as the spacing, about half of the amplitude is left. The numbers depend on the errors and on the smoothing, and rays were used here: structures of about a wavelength and below come out weaker in reality ([page 6](6_resolution.md)). Both limits apply, and the coarser one decides. Close stations do not make the deep part sharper, since the waves that reach it are long.

The spacing also matters for the **shallow part**. It is seen by high frequencies, which fade within a few wavelengths. Only close pairs record them. If the nearest stations are far apart compared with the shortest wavelength wanted, the shallow part stays unknown.

With a fixed number of stations, aperture and spacing pull in opposite directions. Two habits help:

- **Mix the distances.** Irregular positions give many different distances and directions; a regular grid repeats the same few.
- **Prefer an area to a line** if you can. An areal array shows where the noise comes from ([page 4](4_uneven_noise.md)) and has paths that cross. A line gives a section with fewer stations. Its images assume that the ground does not change across the line, and noise from the side cannot be recognised.

## Days: how clear

The wave adds up with time, the chance part only grows with its square root. So the signal-to-noise ratio grows with the **square root of the time** (Sabra et al. 2005; Weaver & Lobkis 2005).

![Signal-to-noise ratio against time](figures/7_recording_time.png)

*Correlations of random noise at two stations 6 km apart, in two bands; medians of 8 trials. Same script.*

The figure holds for noise that is even and always there. Real records need longer, and how much longer cannot be computed beforehand: it depends on the strength and direction of the noise, on the losses in the ground, and on disturbances at the stations. Longer paths and higher frequencies need more time. Two published cases as a guide:

- 5200 stations about 100 m apart in a city, **three weeks**: Rayleigh waves of 0.5–4 Hz, sensitive to the top kilometre (Lin et al. 2013);
- a regional network, **one month**: short-period surface waves across California (Shapiro et al. 2005).

After the first days, correlate what you have. If the waves are clear at the longest distances you need, the time is enough. Record for whole days, since the noise of people follows the hours, and for whole weeks if you can. More time does not remove uneven noise.

## Sensors and sampling rate

The highest frequency needs a sampling rate of at least 2.5 times that frequency in SWANT. The sensors must respond at the **lowest** frequency too: geophones of 5 Hz record waves of 0.3 Hz only weakly. Without response files, SWANT needs the same type of sensor at all stations.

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

Slow and fast ground differ much: at 0.5 Hz nearly all pairs are long enough if the ground is slow, and only 4 if it is fast. Plan with the fast value for the depth of the target. The number of pairs is an upper bound, since noise and losses take their share.

## In SWANT

- The rules by which `swant init` proposes band, time lag and sampling: [How init chooses](../init_rules.md)
- Preparing the input: [Tutorial 0](../tutorial/0_prepare.md)
- `swant checker` needs a finished inversion; to try the whole chain on synthetic data first, begin with the [quick start](../quickstart.md)

## Literature

- Lin et al. (2013), a dense array in a city: [doi:10.1190/geo2012-0453.1](https://doi.org/10.1190/geo2012-0453.1)
- Shapiro et al. (2005), a regional network: [doi:10.1126/science.1108339](https://doi.org/10.1126/science.1108339)
- Luo et al. (2015), short paths: [doi:10.1093/gji/ggv043](https://doi.org/10.1093/gji/ggv043)
- Sabra et al. (2005) and Weaver & Lobkis (2005), how the wave emerges with time: [doi:10.1121/1.2109059](https://doi.org/10.1121/1.2109059), [doi:10.1121/1.1898683](https://doi.org/10.1121/1.1898683)

Full entries: [References](../references.md).
