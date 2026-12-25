# 1. From noise to waves

[中文](1_noise_to_waves.zh.md) | English

After this page you know where the seismic noise comes from, and why correlating the noise of two stations gives the wave that would travel from one to the other.

## Where the noise comes from

The ground is never still. Which source dominates depends on the frequency (review: Bonnefoy-Claudet et al. 2006):

- **Below about 0.5 Hz: the ocean.** The strongest noise, at periods of 3 to 10 s, is made by ocean waves that run against each other; it has twice the frequency of the waves (Ardhuin et al. 2011).
- **Around 1 Hz: wind and local weather.**
- **Above about 1 Hz: people.** Traffic and machines; the level follows day and night, working days and weekends.

The boundary near 1 Hz is not the same everywhere. It matters for your study because the frequency decides how deep you look ([page 2](2_surface_waves.md)): a crustal study lives on ocean noise, a study of the top kilometre largely on people and wind.

Most of these sources push on the surface of the ground, and surface waves lose less amplitude with distance than waves that spread into the depth. This is why surface waves dominate in most noise records.

## Two records that look like nothing

Panel (a) shows one minute of computed noise at two stations 6 km apart: 200 sources all round, each with its own random signal. No wave can be picked by eye. But some of the waves passed A first and B some seconds later, so B holds a delayed and weak copy of part of A.

**Cross-correlation** finds such copies. Shift one record by a time lag, multiply it with the other, add up, and repeat for every lag. The sum is large at the lags where the two records have something in common.

![Noise at two stations and its correlation](figures/1_noise_to_wave.png)

*(a) One minute of computed noise at A and B; (b)–(d) correlation of 1 minute, 1 hour and 10 hours (black), and the curve expected for even noise (orange). Script: `docs/scripts/basics_1_noise.py`.*

One minute gives almost only chance. With more time, what is common to every minute adds up, and the chance part does not. After ten hours the correlation (black) follows the curve expected for noise that comes equally from all sides (orange). It holds two wave trains:

- at positive lags, the wave from A to B;
- at negative lags, the wave from B to A.

This is as if one station had been a source and the other had recorded it. Shapiro and Campillo (2004) showed it with real noise, over distances from about one hundred to more than two thousand kilometres.

## Why sources everywhere give the wave between two stations

The sources are not on the line between the stations, so why does the travel time between the stations come out? The next figure takes the correlation apart by the direction of the source.

![Correlation by source direction](figures/1_source_directions.png)

*(a) The correlation for a source in each direction, red positive, blue negative; (b) the sum. Same script.*

- **Source in line with the stations (0° or 180°).** The wave passes one station, then the other: the delay is the full travel time.
- **Source at the side (90°).** The wave reaches both stations at once: the delay is zero.
- **In between**, the delay is the travel time multiplied by the cosine of the angle.

Now look at the shape of the curve. Near 0° and 180° it is vertical: many neighbouring directions have nearly the same delay, and they add up. Elsewhere the delay changes quickly with direction, so that crests of one direction fall on troughs of the next, and they cancel. The sum keeps the arrivals of the directions close to the line. These are called the *stationary-phase zones* (Snieder 2004).

Two things follow:

1. The noise need not come from one particular place, but it must come from **many directions**, evenly enough for the cancelling to work. [Page 4](4_uneven_noise.md) shows what happens otherwise.
2. The sources near the line arrive slightly early compared with a source exactly on it. For even noise this advance is known, one eighth of a period, and it is taken into account when the phase velocity is measured.

## Try it

600 minutes of random noise, computed for two stations 4 km apart in a ground with a wave speed of 2 km/s. The travel time is 2 s; the largest value should come one eighth of a period (0.12 s at 1 Hz) earlier.

```python
import numpy as np

rng = np.random.default_rng(0)
fs, seconds, c = 10, 60, 2.0  # samples per second, length of a window, wave speed (km/s)
a, b = np.array([-2, 0]), np.array([2, 0])  # two stations 4 km apart
f = np.fft.rfftfreq(fs * seconds, 1 / fs)
band = np.exp(-(((f - 1) / 0.3) ** 2))  # around 1 Hz

angle, away = rng.uniform(0, 2 * np.pi, 200), rng.uniform(20, 40, 200)  # sources all round, 20-40 km away
source = np.c_[away * np.cos(angle), away * np.sin(angle)]
to_a, to_b = (np.exp(-2j * np.pi * np.outer(f, np.hypot(*(source - s).T)) / c) for s in (a, b))

total = 0
for n in range(1, 601):
    noise = rng.normal(size=(f.size, 200)) + 1j * rng.normal(size=(f.size, 200))  # new noise in every window
    record_a, record_b = (noise * to_a).sum(axis=1), (noise * to_b).sum(axis=1)
    total = total + np.conj(record_a) * record_b * band
    if n in (1, 60, 600):
        x = np.abs(np.fft.irfft(total, 10 * fs * seconds))  # ten times finer than the samples
        late = x[100 * fs : 300 * fs].std()
        lag = np.argmax(x[: 100 * fs]) / fs / 10
        print("%3d min: largest at %.2f s, %.0f times the level at late lags" % (n, lag, x.max() / late))
```

```text
  1 min: largest at 1.80 s, 5 times the level at late lags
 60 min: largest at 1.84 s, 19 times the level at late lags
600 min: largest at 1.84 s, 79 times the level at late lags
```

The columns are the minutes used, the lag of the largest value, and its height in units of the chance part at late lags. The lag settles near the expected value, and the wave rises further above the chance part as the minutes add up.

## In SWANT

`swant cc` does this for all pairs of an array, one day after another. It first evens out the spectrum of each record (*whitening*), so that no single frequency dominates, and drops segments with strong disturbances.

- Formulas and conditions: [Methods 1](../methods/1_principle.md); segments, whitening and stacking: [Methods 3](../methods/3_correlation.md)
- Doing it, and judging the result: [Tutorial 2](../tutorial/2_correlate.md)
- Next: [2. Surface waves](2_surface_waves.md)

## Literature

- Bonnefoy-Claudet et al. (2006), where the noise comes from: [doi:10.1016/j.earscirev.2006.07.004](https://doi.org/10.1016/j.earscirev.2006.07.004)
- Ardhuin et al. (2011), noise made by ocean waves: [doi:10.1029/2011JC006952](https://doi.org/10.1029/2011JC006952)
- Shapiro & Campillo (2004), Rayleigh waves out of noise: [doi:10.1029/2004GL019491](https://doi.org/10.1029/2004GL019491)
- Snieder (2004), stationary phase: [doi:10.1103/PhysRevE.69.046610](https://doi.org/10.1103/PhysRevE.69.046610)
- Wapenaar et al. (2010), a tutorial: [doi:10.1190/1.3457445](https://doi.org/10.1190/1.3457445)

Full entries: [References](../references.md).
