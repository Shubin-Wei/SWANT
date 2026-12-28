# Synthetic data

[中文](synthetic.zh.md) | English

The data are computed for a known model and processed like measured ones. Each figure shows the true model, the result of SWANT and their difference. In the tables, *correlation* compares the pattern with the truth and *amplitude* is the regression slope of recovered on true perturbation (both relative to the median outside the structures, where the true anomaly is below 1 %); both are 1 for a perfect result. The radial-anisotropy and wave-equation tables report medians and inner-half means directly, as noted in their sections.

## The true model

All examples use the same ground (`examples/scripts/model3d.py`): layers with Vs from 0.95 km/s at the surface to 3.15 km/s at 2 km, and three structures.

| Structure | Vs against the layers | Depth |
|---|---|---|
| basin | −30 % | surface to 0.6 km |
| dipping fault zone | −20 % | surface to 1.8 km |
| buried pluton | +15 % | 0.6–1.6 km |

Unless stated otherwise, the data are one day of records of 36 stations over 11 × 11 km, processed with the settings that `swant init` suggests.

## Vs from Rayleigh waves

![Change of Vs at three depths: true, SWANT, difference](../figures/validation/vs.svg)

*Change of Vs against the layers at three depths.*

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation | 0.79 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| Amplitude | 0.49 | 0.60 | 0.63 | 0.74 | 0.70 | 0.63 | 0.49 |

```bash
bash examples/quick/run.sh ../swant_quick 8
```

## Vsh from Love waves

![Change of Vsh at three depths: true, SWANT, difference](../figures/validation/vsh.svg)

*Change of Vsh against the layers at three depths. In this model Vsh and Vsv are equal.*

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation | 0.82 | 0.82 | 0.63 | 0.53 | 0.61 | 0.55 | 0.50 |
| Amplitude | 0.82 | 0.84 | 0.68 | 0.54 | 0.39 | 0.33 | 0.35 |

```bash
bash examples/methods/love/run.sh ../swant_quick ../swant_love 8
```

## Velocity maps

![Phase velocity at three periods: true, SWANT, difference](../figures/validation/velocity_maps.svg)

*Phase velocity at three periods, in percent of its median.*

| Period (s) | 0.5 | 0.67 | 1.0 | 1.33 | 2.0 |
|---|---|---|---|---|---|
| Phase velocity, correlation | 0.25 | 0.86 | 0.89 | 0.84 | 0.72 |
| Phase velocity, amplitude | 0.09 | 0.64 | 0.74 | 0.70 | 0.57 |
| Group velocity, correlation | 0.19 | 0.54 | 0.75 | 0.73 | – |
| Group velocity, amplitude | 0.06 | 0.27 | 0.42 | 0.52 | – |

The shortest period of the group velocities is 0.53 s; at 2 s no pair is long enough for one.

```bash
bash examples/methods/maps/run.sh ../swant_quick 8
```

## Radial anisotropy

Correlations of the same stations from theory, with 2 % noise. Vsh is 10 % higher than Vsv in one area and 10 % lower in another, from the surface to 1 km.

![Vsh/Vsv at three depths: true, SWANT, difference](../figures/validation/anisotropy.svg)

*Vsh/Vsv − 1 at three depths.*

| Depth (km) | 0 | 0.2 | 0.3 | 0.5 | 0.75 | 1.5 |
|---|---|---|---|---|---|---|
| First area, true | 1.10 | 1.10 | 1.10 | 1.10 | 1.10 | 1.00 |
| First area, SWANT | 1.11 | 1.11 | 1.08 | 1.04 | 1.00 | 0.98 |
| Second area, true | 0.90 | 0.90 | 0.90 | 0.90 | 0.90 | 1.00 |
| Second area, SWANT | 0.87 | 0.92 | 0.92 | 0.91 | 0.91 | 0.95 |
| Elsewhere, true | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Elsewhere, SWANT | 0.97 | 1.02 | 1.02 | 1.01 | 0.99 | 0.98 |

```bash
bash examples/methods/joint/run.sh ../swant_joint 8
```

## Group velocities

The records of the first section, inverted with `inv.data: phase`, `group` and `both`. Maps of the three models are in the [gallery](../gallery/group_velocity.md).

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Phase, correlation | 0.79 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| Group, correlation | 0.48 | 0.67 | 0.71 | 0.57 | 0.58 | 0.48 | 0.19 |
| Both, correlation | 0.74 | 0.84 | 0.81 | 0.72 | 0.79 | 0.77 | 0.62 |
| Phase, amplitude | 0.49 | 0.60 | 0.63 | 0.74 | 0.70 | 0.63 | 0.49 |
| Group, amplitude | 0.29 | 0.42 | 0.54 | 0.55 | 0.41 | 0.33 | 0.17 |
| Both, amplitude | 0.51 | 0.68 | 0.73 | 0.71 | 0.61 | 0.65 | 0.55 |

```bash
bash examples/methods/group_velocity/run.sh ../swant_quick ../swant_group 8
```

## Travel times from the wave equation

Correlations with travel times from the wave equation, over two round bodies 1.5 and 3 km wide, 15 % slower from the surface to 0.8 km. Maps of the models are in the [gallery](../gallery/wave_travel_times.md). The table gives the mean change of Vs (%) in the inner half of each body.

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|
| True | −15 | −15 | −15 | −15 | 0 | 0 |
| 1.5 km body, rays | −15.5 | −15.2 | −10.6 | −5.8 | −0.3 | 2.7 |
| 1.5 km body, waves | −17.0 | −17.2 | −14.7 | −10.2 | −4.6 | −1.8 |
| 3 km body, rays | −16.9 | −16.1 | −14.7 | −11.9 | −4.0 | 1.7 |
| 3 km body, waves | −16.6 | −16.0 | −15.2 | −12.4 | −5.6 | −0.8 |

```bash
bash examples/methods/waves/run.sh ../swant_waves 8
```

## Areal array

100 stations 1.5 km apart. Part 1 of the example computes two days of records over the layers alone; part 2 computes the correlations of the full model from theory, with the first higher mode.

![Change of Vs at three depths below 100 stations: true, SWANT, difference](../figures/validation/areal.svg)

*Part 2: change of Vs against the layers at three depths.*

| Depth (km) | 0 | 0.2 | 0.3 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation | 0.91 | 0.87 | 0.82 | 0.65 | 0.71 | 0.74 | 0.63 |
| Amplitude | 0.80 | 0.63 | 0.48 | 0.36 | 0.42 | 0.39 | 0.30 |

| Error of the velocities | Phase, median | Phase, 95 % within | Group, median |
|---|---|---|---|
| Part 1, from records | 0.17 % | 1.66 % | 1.02 % |
| Part 2, from correlations | 0.12 % | 2.43 % | 0.62 % |

```bash
bash examples/workflows/areal/run.sh ../swant_areal 8
```

## Line

81 stations 0.2 km apart, in the same two parts.

![Change of Vs along the line: true, SWANT, difference](../figures/validation/line.svg)

*Part 2: change of Vs against the layers along the line.*

The basin and the fault zone come back at their depths. The fast body does not: it lies at 0.6–1.6 km and appears below 1.5 km. Few pairs of the line are long enough for the waves that reach it.

| Depth (km) | 0 | 0.2 | 0.3 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation | 0.95 | 0.96 | 0.91 | 0.71 | 0.75 | 0.66 | 0.77 |
| Amplitude | 1.09 | 1.03 | 0.82 | 1.03 | 0.90 | 0.61 | 0.88 |

| Error of the velocities | Phase, median | Phase, 95 % within | Group, median |
|---|---|---|---|
| Part 1, from records | 0.19 % | 1.52 % | 1.09 % |
| Part 2, from correlations | 0.21 % | 2.27 % | 0.81 % |

```bash
bash examples/workflows/line/run.sh ../swant_line 8
```
