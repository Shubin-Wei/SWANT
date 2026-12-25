# Account for attenuation

[中文](attenuation.zh.md) | English

## What it does

Rock and soil absorb energy, and waves of higher frequency then travel slightly faster. With the quality factor of S waves in `inv.qs`, SWANT takes this part out of the velocities before the inversion, so that it does not come out as structure.

## When to use it

- The frequencies span a wide range and the ground is loose, so that Q is low, and you know Q from other work.
- Before comparing Vs with borehole logs or laboratory values, which are measured at much higher frequencies.
- Not without a value for Q: SWANT does not measure it.

## How to run it

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]   # [depth_km, Q of S waves], or one number
  qs_reference_hz: 1                   # the frequency at which the resulting Vs holds
```

```bash
swant inv -c my.yaml
```

The numbers are an example; put in those of your site.

## What to look at

- `4_inv/log.txt` lists the average of 1/Q for each period.
- `4_inv/figures/start_model.png` and `residuals.png`, as after any inversion. The periods are those after the correction, a few percent from the measured ones.
- The model with and without `inv.qs`: the difference is the part that attenuation makes up.

## Limits

The size of the effect: for body waves with a quality factor Q that does not depend on frequency ([Liu et al. 1976](https://doi.org/10.1111/j.1365-246X.1976.tb01261.x); Aki & Richards 2002, chapter 5)

```math
\frac{v(f_2)}{v(f_1)} \approx 1 + \frac{1}{\pi Q}\ln\frac{f_2}{f_1}
```

For surface waves this is applied to Vp and Vs of every layer. On a uniform half-space the phase velocity changes by nearly the same amount; on a layered model by about c/U times as much, because the wave also samples other depths. From 0.5 to 5 Hz:

| Q of S waves | Body wave | Rayleigh wave, soft layers over rock (Vs 0.4–2.8 km/s) |
|---|---|---|
| 20 | 3.7 % | 4.2–4.6 % |
| 50 | 1.5 % | 1.7–1.8 % |
| 80 | 0.9 % | 1.0–1.1 % |

(The range: Q of P waves twice that of S waves, or equal to it.) Without `inv.qs`, SWANT computes dispersion for purely elastic layers, so Vs constrained by high frequencies comes out slightly too high relative to Vs constrained by low ones; on loose sediments, where Q is low, the effect is not negligible. A wrong Q leaves the corresponding part.

With `inv.qs`, the Vs obtained is that at `inv.qs_reference_hz`; without it, that at the frequencies measured. Either lies below velocities from borehole logs or laboratory samples, which use much higher frequencies.

How much is left after the correction is in [methods section 6](../methods/6_inversion.md#attenuation): in the inversion of a synthetic line with Q = 20 the error of Vs fell from 3.1 to 0.7 % in the median. `inv.qs` is not applied to a model reference of `swant disp` or to `swant maps`.

## See also

- Principle: [methods section 6](../methods/6_inversion.md#attenuation)
- Settings: [Parameters](../parameters.md#inv-step-4)
