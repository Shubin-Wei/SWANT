# Results compared

[中文](comparison.zh.md) | English

These pages compare SWANT with known answers and with published results. For each comparison they give the data, what was done, the figures and what follows from them, whether it speaks for the method or not. Click a picture for its comparison.

## Synthetic data against the truth

The data are computed for a known model, so the result can be laid beside the truth. [All of them on one page](comparison/synthetic.md), with checks, corrections and single steps against exact solutions.

### Results

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} Velocity maps
:img-top: figures/gallery/maps.png
:img-alt: Velocity maps
:link: comparison/synthetic.html#velocity-maps
:link-type: url

Phase: correlation 0.72–0.89 from 0.67 to 2 s; group: 0.54–0.75
:::

:::{grid-item-card} 3-D Vs
:img-top: figures/gallery/quick.png
:img-alt: 3-D Vs
:link: comparison/synthetic.html#vs-and-vsh
:link-type: url

Correlation 0.65–0.83 down to 1.5 km, half to three quarters of the amplitude
:::

:::{grid-item-card} 3-D Vsh
:img-top: figures/gallery/love.png
:img-alt: 3-D Vsh
:link: comparison/synthetic.html#vs-and-vsh
:link-type: url

Correlation 0.82–0.83 down to 0.2 km, 0.50–0.63 below
:::

:::{grid-item-card} Radial anisotropy
:img-top: figures/gallery/joint.png
:img-alt: Radial anisotropy
:link: comparison/synthetic.html#radial-anisotropy
:link-type: url

±10 % recovered down to 0.3 km
:::
::::

### Options of the inversion

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} Group velocities
:img-top: figures/gallery/group_velocity.png
:img-alt: Group velocities
:link: comparison/synthetic.html#group-velocities
:link-type: url

Alone weaker than phase velocities at every depth
:::

:::{grid-item-card} Travel times of waves
:img-top: figures/gallery/waves.png
:img-alt: Travel times of waves
:link: comparison/synthetic.html#travel-times-of-waves
:link-type: url

−14.9 % in a small body, −10.9 % with rays, −15 % true
:::
::::

### Larger arrays

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} Areal array, 100 stations
:img-top: figures/gallery/areal.png
:img-alt: Areal array, 100 stations
:link: comparison/synthetic.html#areal-array
:link-type: url

Phase velocities to 0.17 %; all structures found
:::

:::{grid-item-card} Line, 81 stations
:img-top: figures/gallery/line.png
:img-alt: Line, 81 stations
:link: comparison/synthetic.html#line
:link-type: url

Phase velocities to 0.19 %; the deep body is missed
:::
::::

## Measured data against published results

The truth is not known; a published result is another estimate. [Both on one page](comparison/published.md).

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} Western United States: phase velocities
:img-top: figures/gallery/regional.png
:img-alt: Western United States: phase velocities
:link: comparison/published.html#western-united-states-phase-velocities
:link-type: url

Median difference 0.3–0.4 % at 10–25 s, 1.0 % at 8 s
:::

:::{grid-item-card} Southern Tibet: radial anisotropy
:img-top: figures/gallery/tibet.png
:img-alt: Southern Tibet: radial anisotropy
:link: comparison/published.html#southern-tibet-radial-anisotropy
:link-type: url

Vs within 2.3 % from 15 to 50 km; the anisotropy has opposite signs at 40–50 km
:::
::::

## How to read the numbers

- **Correlation** compares the pattern: 1 when highs and lows are where they are in the truth.
- **Share of the amplitude** is the slope of the recovered against the true anomalies: below 1 they come out too weak, as smoothing makes them.
- Depths and percentages hold for the array and the noise of each comparison. For your own data use the [checkerboard](howto/checkerboard.md).

```{toctree}
:hidden:

comparison/synthetic
comparison/published
```
