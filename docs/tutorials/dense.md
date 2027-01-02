# Dense array

[中文](dense.zh.md) | English

This tutorial images the upper three kilometres below 100 stations 1.5 km apart. The records are synthetic, so the result can be compared with the true model. The steps are those of the [regional network](regional.md), where each figure is explained in more detail; this page covers what is different for a dense array.

On 12 cores it takes 5 minutes to make the records and 4 minutes to reach the model.

## Records

`swant example` computes two days of noise recorded at the stations:

```bash
swant example dense -o dense
```

The ground is a sedimentary basin beside a dipping fault, with a granite body on the other side. The velocities are measured ones from the literature:

- rock: the generic rock profile of [Boore and Joyner (1997)](https://doi.org/10.1785/BSSA0870020327), 2.2 km/s at 0.5 km and 3.1 km/s at 3 km;
- basin: 0.5 km/s at the surface, increasing by 1 km/s per kilometre, 0.6 km deep ([Yoshimoto and Takemura, 2014](https://doi.org/10.1186/1880-5981-66-100));
- granite: 2.8–3.5 km/s, its top at 0.3 km ([Boness and Zoback, 2004](https://doi.org/10.1029/2003GL019020));
- fault zone: 1.5 km wide, up to 45 % slower than the rock ([Cochran et al., 2009](https://doi.org/10.1130/G25306A.1)).

![Map of the stations](../figures/dense/stations.svg)

*The 100 stations.*

## Configuration

```bash
swant init -o dense.yaml --raw dense/raw --stations dense/stations.txt \
    --out dense_output --velocity 0.4 3.4
```

`--velocity` gives the slowest and the fastest surface wave expected, in km/s. Give it for every dense array: soft ground near the surface needs a low first value.

:::{tip}
For your own array, estimate the slow value from the geology: about 0.9 times the shear velocity of the softest ground. Increase the fast value if the ridge in the array spectrum is cut off at the top.
:::

Set the sections, one across the fault and one along it. The stations are invented, so the maps are drawn without relief:

```yaml
plots:
  relief: null
  section_lines: [[104.938, 35.024, 105.067, 34.986], [104.999, 34.946, 105.044, 35.047]]
```

## Cleaning and cross-correlation

```bash
swant clean -c dense.yaml
swant cc -c dense.yaml
```

![Correlations against distance as an image](../figures/dense/ccf_image.svg)

*Correlations averaged over narrow ranges of distance, 0.5–1 s. The 4950 pairs show the surface wave at positive and negative lags.*

![Energy of the noise against direction and slowness](../figures/dense/noise_direction.svg)

*Energy of the noise against direction and slowness. The noise comes from all directions.*

Roads and plants are often close to a dense array. Arrivals between the two branches of the V point to such sources; [`swant sources`](../features/correlation.md#noise-sources-near-the-array) locates them.

## Dispersion

```bash
swant disp -c dense.yaml
```

![Array spectrum with the reference curve](../figures/dense/fj_reference.svg)

*F-J spectrum and reference curve (black). Dashed: the longest wavelength that is measured, half the longest distance between stations.*

![Dispersion curves of all pairs](../figures/dense/dispersion.svg)

*Group velocity (left) and phase velocity (right) of all pairs, the reference (red), and the median with one standard deviation (black).*

Near 1.3 s the ridge splits in two: the rock gives the slower part and the granite the faster one, while the paths through the basin are slower than both. One curve cannot fit all of them, and `log.txt` warns that the reference does not agree with the measured group velocities. The reference still lies within 6 % of the median phase velocity at every period, close enough to count the cycles.

:::{note}
Where one part of an array stands on rock and another on thick sediments, one reference curve may not suit all pairs. See [Reference for parts of an array](../features/dispersion.md#reference-for-parts-of-an-array).
:::

## Inversion

```bash
swant inv -c dense.yaml
```

![Vs at six depths](../figures/dense/slices.svg)

*Vs at six depths. Each map has its own colour scale.*

The maps show the basin and the fault zone (slow) and the granite (fast). The basin disappears below 1 km, the fault zone continues to greater depth.

![Starting model and final models](../figures/dense/vs_model_1d.svg)

*Starting model (dashed), the final model below each place (coloured) and its median (black).*

:::{tip}
The summary in `log.txt` lists how many nodes reach the limits of Vs. If there are many, lower `inv.vs_min_kms` or raise `inv.vs_max_kms`.
:::

## Comparison with the true model

![True model and result along two sections](../figures/dense/true_sections.svg)

*Vs along the two sections: the true model (upper panel of each pair) and the result (lower panel).*

The true model is in `dense/true_model.csv`, with the columns longitude, latitude, depth and Vs. This figure was drawn by a script of the website and is not in `dense_output`.

The basin, the fault zone and the granite appear at the right places. Three differences are typical of surface waves:

- **Near the surface.** The shortest wavelength is 0.6 km, so the data only give an average above about 0.2–0.3 km. The true velocity rises steeply there, and the result is too fast at the surface.
- **Sharp boundaries become gradual.** The bottom of the basin and the sides of the granite are smoothed.
- **Weaker at depth.** The fault zone fades below about 2 km, where the waves are much longer than it is wide.

## Resolution and errors

```bash
swant checker -c dense.yaml --size 3
swant resolution -c dense.yaml --errors
```

![Checkerboard with cells of 3 km](../figures/dense/checker.svg)

*Input pattern and the recovered pattern at six depths, with the share of the amplitude that is recovered.*

Cells of 3 km, twice the station spacing, are recovered with 83 % of their amplitude down to 0.6 km and with 38 % at 3 km.

![Standard deviation of Vs at six depths](../figures/dense/errors.svg)

*Standard deviation of Vs.*

The standard deviation is 2–4 % at most places and several times larger in the basin. The comparison with the true model agrees: between 0.2 and 1 km the result differs from it by 5–13 % outside the basin and by 12–24 % inside (root mean square). Few paths cross the basin at short periods, because the fastest path between two stations goes around it.

## Next

- [Line of stations](line.md): the same ground along one line.
- [Validation](../validation.md): all comparisons with true and published models.
- [Design of an array](../manual/8_array_design.md): station spacing and aperture for a given target.
