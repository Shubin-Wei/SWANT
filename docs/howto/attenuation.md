# Account for attenuation

[中文](attenuation.zh.md) | English

Ground that absorbs energy lets high frequencies travel slightly faster than low ones. With the quality factor Q of S waves in `inv.qs`, SWANT takes this part out of the velocities before the inversion, so that it does not turn into structure.

**Where it belongs:** `swant inv`; both waves.

## When to use it

- The band is wide and the ground loose (low Q), and you know Q from other work. SWANT does not measure Q.
- You want to compare Vs with well logs or laboratory tests, which work at much higher frequencies.

From 0.5 to 5 Hz the phase velocity of Rayleigh waves on soft ground over bedrock changes by:

| Q of S waves | Change of velocity |
|---|---|
| 20 | 4.2–4.6 % |
| 50 | 1.7–1.8 % |
| 80 | 1.0–1.1 % |

## Run it

Replace these numbers with values for your area:

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]   # [depth_km, Q of S waves], or one number
  qs_reference_hz: 1                   # the frequency at which the resulting Vs holds
```

```bash
swant inv -c my.yaml
```

## Look at the result

- `4_inv/log.txt` lists the mean 1/Q used at each period.
- `4_inv/figures/start_model.png` and `residuals.png` are read as usual.
- The difference between the models with and without `inv.qs` is the part due to attenuation.

## Notes

- The resulting Vs holds at `qs_reference_hz`. Without `inv.qs` it holds at the measured frequencies.
- An error of Q leaves the same share of the effect in the model.
- `swant maps` and the reference of `swant disp` do not use `inv.qs`.

## See also

- Method: [Methods 6](../methods/6_inversion.md#attenuation)
- Settings: [Parameters](../parameters.md#inv-step-4)
