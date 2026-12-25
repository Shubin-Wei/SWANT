# 6. Resolution, and what a checkerboard tells

[中文](6_resolution.zh.md) | English

After this page you know what sets the size of the smallest structure an array can show, how to read a checkerboard test, and which errors it cannot show.

## What sets the resolution

A model is a blurred picture of the ground. **Resolution** is the size of the blur. Four things set it, and the largest of them decides:

1. **The paths.** Structure is located by paths that cross. Where no path passes, nothing is known; where all paths run the same way, anomalies are stretched along them.
2. **The wavelength.** A wave does not feel a line but a zone around the ray. It goes around bodies much smaller than its wavelength, which hardly delay it. The wavelength is the natural scale of the horizontal resolution.
3. **The smoothing.** It spreads every anomaly over its surroundings ([page 5](5_dispersion_to_vs.md)).
4. **The errors of the data.** Larger errors need more smoothing.

Resolution therefore changes within a model. It is best in the middle of the array and poor at its edges. It becomes coarser with depth, because deep structure is seen only by long waves, and these can be measured on fewer paths.

## The checkerboard test

The test asks: *if the ground looked like this, would I see it?*

1. Invent a ground with a regular pattern of fast and slow squares.
2. Compute the travel times on the paths of your data, and add errors as large as the real ones.
3. Invert them with the settings used for the real data.
4. Compare the result with the pattern.

![Checkerboards of two sizes](figures/6_two_sizes.png)

*64 stations with a spacing of 2 km, straight paths, errors of 1 %. Top: patterns of 4 and 1 km. Bottom: what the inversion returns; the number is the share of the amplitude recovered. Script: `docs/scripts/basics_6_resolution.py`.*

The large pattern comes back almost whole. Of the small one, a third of the amplitude is left, and the squares are distorted: structures of 1 km in this model could not be trusted.

Three habits help when reading such a test:

- **Try several sizes.** One pattern says something about its own size only. A large pattern can be lost where a small one is recovered (Lévêque et al. 1993), so a good result at a small size does not vouch for larger ones.
- **Look at the strength, not only at the pattern.** If half of the amplitude comes back, real anomalies of that size will be about twice as strong as in the model.
- **Look at the place and depth you want to interpret**, not at the average.

## What a checkerboard cannot tell

The synthetic data are made with the assumptions of the inversion. Whatever is wrong with these assumptions is wrong on both sides, and drops out. The test says nothing about

- **wrong measurements**: a wrong number of cycles, a higher mode, uneven noise ([page 3](3_phase_and_group.md), [page 4](4_uneven_noise.md));
- **wrong assumptions about the ground**, such as Vp/Vs;
- **the physics left out**. The next figure is an example.

![The same checkerboard with rays and with waves](figures/6_rays_and_waves.png)

*A pattern as large as the wavelength (2 km), inverted along rays. (b) Travel times computed along rays too, as in an ordinary checkerboard; (c) travel times of waves, which also feel the ground beside the path (first-order scattering in two dimensions). Same script.*

The ordinary test promises 65 % of the amplitude, waves leave 30 %. For structures of about one wavelength and smaller, a checkerboard computed with rays is too optimistic; the figures of [Limits](../methods/8_limits.md#anomalies-about-as-small-as-the-wavelength) say by how much on single paths. `swant checker --waves` computes the test with the travel times of waves ([tutorial, step 5](../tutorial/5_resolution.md)).

A checkerboard is therefore a necessary test, not a sufficient one. A structure that the test does not return should not be interpreted. A structure that it returns still depends on correct data.

## Averaging kernels

There is a more direct answer. For each point of the model one can compute over which region of the ground its value is an average, and with what weights. This is the **averaging kernel** (Backus & Gilbert 1968). It gives a width and a depth range in kilometres and needs no pattern. It shows too when a value at 2 km depth is really made by the ground at 1.5 km. It rests on the same assumptions as the checkerboard, so the list above holds for it as well.

## Try it

A line of 16 stations over 20 km, patterns of four sizes, two smoothing weights:

```python
import numpy as np

rng = np.random.default_rng(0)
stations = np.sort(rng.uniform(0, 20, 16))  # a line of 16 stations, 20 km long
x = np.arange(0.1, 20, 0.2)  # cells of 0.2 km
i, j = np.triu_indices(16, 1)
# share of each cell in each path: the travel-time residual is the mean of the slowness change along the path
G = ((x > stations[i][:, None]) & (x < stations[j][:, None])).astype(float)
G, i, j = G[G.sum(axis=1) > 0], i[G.sum(axis=1) > 0], j[G.sum(axis=1) > 0]
G /= G.sum(axis=1, keepdims=True)
D = np.diff(np.eye(x.size), axis=0)  # differences of neighbours, for the smoothing
seen = G.sum(axis=0) > 0
for size in (5, 2.5, 1, 0.5):
    true = 0.1 * np.sin(np.pi * x / size)  # +-10 %, alternating every size km
    data = G @ true + 0.01 * rng.normal(size=len(G))
    for weight in (0.1, 1):
        found = np.linalg.solve(G.T @ G + weight**2 * D.T @ D, G.T @ data)
        share = np.sum(true[seen] * found[seen]) / np.sum(true[seen] ** 2)
        print("pattern of %.1f km, smoothing %.1f: %3.0f %% recovered" % (size, weight, 100 * share))
```

```text
pattern of 5.0 km, smoothing 0.1:  99 % recovered
pattern of 5.0 km, smoothing 1.0:  94 % recovered
pattern of 2.5 km, smoothing 0.1:  55 % recovered
pattern of 2.5 km, smoothing 1.0:  47 % recovered
pattern of 1.0 km, smoothing 0.1:  22 % recovered
pattern of 1.0 km, smoothing 1.0:  14 % recovered
pattern of 0.5 km, smoothing 0.1:   6 % recovered
pattern of 0.5 km, smoothing 1.0:   3 % recovered
```

The mean station spacing is a little over 1 km. Patterns well above it return, smaller ones are lost, and stronger smoothing removes more of them.

## In SWANT

- `swant checker` and `swant resolution`, how they are computed: [Methods 7](../methods/7_resolution.md)
- Which sizes to test, and how to interpret: [Tutorial 5](../tutorial/5_resolution.md)
- Next: [7. Designing an array](7_array_design.md)

## Literature

- Lévêque et al. (1993), the classic warning about checkerboards: [doi:10.1111/j.1365-246X.1993.tb05605.x](https://doi.org/10.1111/j.1365-246X.1993.tb05605.x)
- Rawlinson & Spakman (2016), sensitivity tests in tomography: [doi:10.1093/gji/ggw084](https://doi.org/10.1093/gji/ggw084)
- Yoshizawa & Kennett (2002), the zone a surface wave feels: [doi:10.1046/j.1365-246X.2002.01659.x](https://doi.org/10.1046/j.1365-246X.2002.01659.x)
- Backus & Gilbert (1968), averaging kernels: [doi:10.1111/j.1365-246X.1968.tb00216.x](https://doi.org/10.1111/j.1365-246X.1968.tb00216.x)

Full entries: [References](../references.md).
