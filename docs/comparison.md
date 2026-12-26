# Results compared

[中文](comparison.zh.md) | English

These pages compare SWANT with known answers and with published results. For each comparison they give the data, what was done, the numbers and what follows from them, whether it speaks for the method or not.

- [Synthetic data against the truth](comparison/synthetic.md): every method of the tutorials, two complete arrays, and single steps against exact solutions and other programs.
- [Measured data against published results](comparison/published.md): phase velocities in the western United States, and radial anisotropy in southern Tibet.

| Method | Compared with | Result |
|---|---|---|
| [Rayleigh waves: Vs](comparison/synthetic.md#models-of-vs-and-vsh) | true model, 36 stations | correlation 0.65–0.83 with the true structures from the surface to 1.5 km; 49–74 % of their amplitude |
| [Love waves: Vsh](comparison/synthetic.md#models-of-vs-and-vsh) | true model, 36 stations | correlation 0.82–0.83 down to 0.2 km, 0.50–0.63 below; 33–84 % of the amplitude |
| [Both waves: Vsh/Vsv](comparison/synthetic.md#both-waves) | true model, 36 stations | ±10 % recovered down to 0.3 km; below, +10 % fades and −10 % reaches too deep |
| [Both waves: Vsh/Vsv](comparison/published.md#southern-tibet-radial-anisotropy) | published model, southern Tibet | Vs within 2.4 % on average from 15 to 50 km; Vsh/Vsv has the opposite sign at 40–50 km |
| [Maps of phase velocity](comparison/published.md#western-united-states-phase-velocities) | published maps, western United States | median difference 0.3–0.4 % at 10–25 s, 1.0 % at 8 s |
| [Maps of phase and group velocity](comparison/synthetic.md#maps-of-velocity) | true maps, 36 stations | phase: correlation 0.72–0.89 from 0.67 to 2 s; group: 0.54–0.75; neither usable at 0.5 s |
| [Group velocities](comparison/synthetic.md#models-of-vs-and-vsh) | true model, 36 stations | alone weaker than phase velocities at every depth; together about as good |
| [Travel times of waves](comparison/synthetic.md#travel-times-of-waves) | true model, bodies of 1.5 and 3 km | −14.9 % recovered in the small body at 0.4 km against −10.9 % with rays; the truth is −15 % |

How to read the numbers:

- **Correlation** compares the pattern: 1 when highs and lows are where they are in the truth.
- **Share of the amplitude** is the slope of the recovered against the true anomalies: below 1 they come out too weak, as smoothing makes them.
- Depths and percentages hold for the array and the noise of each comparison. For your own data use the [checkerboard](howto/checkerboard.md).

```{toctree}
:hidden:

comparison/synthetic
comparison/published
```
