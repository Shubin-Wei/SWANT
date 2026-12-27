# Single steps

[中文](steps.zh.md) | English

Each calculation is compared with an exact solution, an independent program or the truth of a synthetic example.

## Calculations

| Calculation | Compared with | Largest difference |
|---|---|---|
| Rayleigh phase and group velocity of layered ground | `surfdisp96` of DSurfTomo, 40 random models | 0 |
| Sensitivity of Rayleigh velocities to depth | DSurfTomo | 0.1 % |
| Love velocity in ground with Vsh ≠ Vsv | finite elements | 0.008 % |
| Travel times from the wave equation on a uniform map | exact solution | 0.0014 periods |
| Velocities after the correction for attenuation | velocities without attenuation | 0.2 % (the effect: 9 %) |

These comparisons run with the test suite:

```bash
python -m pytest tests
```

## Measurements

| Step | Compared with | Result | Example |
|---|---|---|---|
| Correlations of 100 stations, 1.5–4.5 Hz | theory | correlation 0.995 | `workflows/areal` |
| Correlations of 100 stations, 0.4–1.2 Hz | theory | correlation 0.66 | `workflows/areal` |
| Phase velocities of 36 stations | true velocities | median error 0.59 % | `methods/reference` |
| Correlations read from files, right convention | true velocities | median error 0.6 % | `methods/existing_correlations` |
| Correlations read from files, sign reversed (dC/dt for −dC/dt) | true velocities | median error 13 % | `methods/existing_correlations` |
| Source inside the array | its true place | 0.27 km (wavelength 3.5 km) | `methods/noise_sources` |
| Azimuths of 36 stations | true azimuths | half within 0.5°, largest 2.6° | `methods/love` |

Noise from one side, paths of 2–3 wavelengths (`methods/noise_direction`):

| Median error by azimuth of the path | Lowest | Highest |
|---|---|---|
| without `disp.direction_correction` | −1.05 % | +0.57 % |
| with it | −0.67 % | +0.16 % |

Model values against the truth averaged with the kernels of [`swant resolution`](../gallery/averaging_kernels.md) (`methods/resolution`):

| Depth (km) | 0.4 | 1.0 | 2.0 |
|---|---|---|---|
| Difference | within 3 % | within 3 % | +5 % |

The examples are in the folder `examples/`; each has a script `run.sh`:

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```
