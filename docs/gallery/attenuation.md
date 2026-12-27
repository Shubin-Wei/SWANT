# Attenuation

[中文](attenuation.zh.md) | English

In ground that absorbs energy, high frequencies travel slightly faster than low ones. Given the quality factor Q of S waves, `swant inv` takes this part out of the velocities, so that it does not turn into structure.

![Change of velocity with frequency for three values of Q](../figures/gallery/attenuation.svg)

*Change of S-wave velocity with frequency for constant Q, relative to 1 Hz.*

## Commands

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]    # [depth_km, Q of S waves], or one number
  qs_reference_hz: 1                    # Hz, the frequency at which the resulting Vs holds
```

```bash
swant inv -c my.yaml
```

Replace the numbers with those of your area. SWANT does not measure Q. The summary at the end of `4_inv/log.txt` lists the mean Q that the waves of each period sense.

From 0.5 to 5 Hz the phase velocity of Rayleigh waves on soft ground over bedrock changes by:

| Q of S waves | Change |
|---|---|
| 20 | 4.2–4.6 % |
| 50 | 1.7–1.8 % |
| 80 | 1.0–1.1 % |

## Notes

- Use it for a wide band on loose ground, and to compare Vs with well logs or laboratory tests, which work at much higher frequencies.
- An error of Q leaves the same share of the effect in the model.
- `swant maps` and the reference curve do not use `inv.qs`.

[Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#inv-step-4)
