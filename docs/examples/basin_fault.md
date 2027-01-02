# Vs below a basin and a fault zone

[中文](basin_fault.zh.md) | English

This example images the upper three kilometres of a sedimentary basin, a fault zone and a granite body with 100 stations 1.5 km apart. The records are synthetic, so the result can be compared with the true model. The steps and figures are explained in the [guide](../guide/data.md); this page gives the settings that differ and the result.

On 12 cores it takes 4 minutes to make the records and 4 minutes to reach the model.

## Model and records

`swant example` computes two days of noise at the stations:

```bash
swant example dense -o dense
```

The model has the shapes of such an area: a winding fault that dips at 65°, a basin that is deepest beside it and has a step in its floor, and a granite with an uneven outline and a domed top. The velocities are measured ones from the literature:

- rock: the generic rock profile of [Boore and Joyner (1997)](https://doi.org/10.1785/BSSA0870020327), 2.2 km/s at 0.5 km and 3.1 km/s at 3 km;
- basin: 0.5 km/s at the surface, increasing by 1 km/s per kilometre, up to 0.6 km deep ([Yoshimoto and Takemura, 2014](https://doi.org/10.1186/1880-5981-66-100));
- granite: 2.8 km/s at 0.8 km and 3.25 km/s at 2.15 km, its highest point at 0.3 km ([Boness and Zoback, 2004](https://doi.org/10.1029/2003GL019020));
- fault zone: up to 45 % slower than the rock and 1.5 km wide at the surface ([Cochran et al., 2009](https://doi.org/10.1130/G25306A.1)), narrower below ([Finzi et al., 2009](https://doi.org/10.1007/s00024-009-0522-1)) and uneven along the fault ([Yang et al., 2014](https://doi.org/10.1002/2014JB011548));
- everywhere: small random variations of 5 %, with the statistics of borehole logs ([Savran and Olsen, 2019](https://doi.org/10.1093/gji/ggz399)).

![Map of the stations](../figures/dense/stations.svg)

*The 100 stations.*

## Settings

```bash
swant init -o dense.yaml --raw dense/raw --stations dense/stations.txt \
    --out dense_output --velocity 0.4 3.4
```

`--velocity` gives the slowest and the fastest surface wave expected, in km/s. Soft ground near the surface needs a low first value, about 0.9 times its shear velocity.

One section runs across the fault and one along it. The stations are invented, so the maps are drawn without relief:

```yaml
plots:
  relief: null
  section_lines: [[104.938, 35.024, 105.067, 34.986], [104.999, 34.946, 105.044, 35.047]]
```

```bash
swant clean -c dense.yaml
swant cc -c dense.yaml
swant disp -c dense.yaml
swant inv -c dense.yaml
```

## Dispersion

![Array spectrum with the reference curve](../figures/dense/fj_reference.svg)

*F-J spectrum and reference curve (black). Dashed: the longest wavelength that is measured, half the longest distance between stations.*

The curve follows one continuous ridge. The paths through the basin are much slower; they form the lower part of the grey bundle in the next figure. At every period the reference lies within 3 % of the median phase velocity, close enough to count the cycles. Where parts of an array differ more, use a [reference for parts of the array](../guide/dispersion.md#reference-for-parts-of-an-array).

![Dispersion curves of all pairs](../figures/dense/dispersion.svg)

*Group velocity (left) and phase velocity (right) of all pairs (grey), with the median and one standard deviation (black). Red: the reference.*

## Model and comparison

![Vs at six depths](../figures/dense/slices.svg)

*Vs at six depths. Each map has its own colour scale.*

The maps show the basin and the fault zone (slow) and the granite (fast). The winding of the fault and the outline of the basin can be recognised. Below the basin the fault zone continues to about 2 km.

![True model and result along two sections](../figures/dense/true_sections.svg)

*Vs along the two sections: the true model (upper panel of each pair) and the result (lower panel).*

The true model is in `dense/true_model.csv`, with the columns longitude, latitude, depth and Vs. This figure was drawn by a script of the website and is not in `dense_output`.

The basin, the fault zone and the granite appear at the right places. Between 0.2 and 1 km the result differs from the true model by 5–14 % outside the basin and by 15–31 % inside, where the sediments are thicker than 0.15 km (root mean square at each depth). Between 1.5 and 3 km the difference is 3–7 %. Three differences are typical of surface waves:

- **Near the surface.** The shortest wavelength is 0.6 km, so the data only give an average above about 0.2–0.3 km. The true velocity rises steeply there, and the result is about 50 % too fast in the top layer.
- **Sharp boundaries become gradual.** The bottom of the basin is smoothed over depth, so the velocity just below it is too low. The step in its floor and the small random variations cannot be seen.
- **Weaker at depth.** The fault zone fades below about 2 km, where the waves are much longer than it is wide.

## Resolution and errors

```bash
swant checker -c dense.yaml --size 3
swant resolution -c dense.yaml --errors
```

![Checkerboard with cells of 3 km](../figures/dense/checker.svg)

*Input pattern and the recovered pattern at six depths, with the share of the amplitude that is recovered.*

Cells of 3 km, twice the station spacing, are recovered with 83 % of their amplitude down to 0.6 km and with 35 % at 3 km. The standard deviation is 2–5 % outside the basin and 30–50 % in its upper 0.6 km (median at each depth): few paths cross it at short periods, because the fastest path between two stations goes around it.
