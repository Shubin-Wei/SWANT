# Image bodies as small as the wavelength

[中文](wave_travel_times.zh.md) | English

By default travel times are computed along rays. A real wave passes around a small body, so its delay is smaller than a ray predicts, and the body comes out too weak. With `inv.travel_times: waves` the phase travel times are computed for the waves themselves.

## When to use it

When structures up to about two wavelengths wide matter. For larger ones rays give nearly the same result much faster.

The table gives the true delay as a share of the delay along the ray, for a round body 5 % slower than its surroundings halfway between two stations:

| Diameter of the body | Path of 4 wavelengths | 6 wavelengths | 10 wavelengths |
|---|---|---|---|
| 0.5 wavelength | 30 % | 25 % | 19 % |
| 1 wavelength | 63 % | 51 % | 39 % |
| 2 wavelengths | 116 % | 100 % | 78 % |

## Run it

```yaml
inv:
  travel_times: waves
```

```bash
swant inv     -c my.yaml
swant checker -c my.yaml --size 2 --waves
```

`swant maps`, `swant lcurve`, `swant resolution` and `swant joint` follow the same setting.

## Look at the result

- `4_inv/log.txt`: the line `end of the iterations` says whether they converged.
- `4_inv/figures/slices.png`: compare it with a run with rays in another `output_dir`. Large structures should agree; small ones become stronger.

## Notes

- Check the cycle counts in `3_disp` first. With waves a residual cannot exceed half a cycle, so a wrong count does not show in the residuals.
- A smaller `inv.weight` recovers more of small bodies with waves, which it hardly does with rays.
- Bodies below about 0.3 wavelengths can be detected, but a small strong one cannot be told from a wider weak one.
- It needs more time and memory. An array of 100 stations with 22 000 travel times on 81 × 81 nodes took about three times as long as with rays, and up to 17 GB.
- It applies to phase velocities and cannot be combined with `data.topography`. Group travel times always follow rays.

## See also

- Example: [Bodies about as small as the wavelength](../examples/waves.md)
- Method: [Methods 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)
- Settings: [Parameters](../parameters.md#inv-step-4)
