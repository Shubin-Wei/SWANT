# Image bodies about as small as the wavelength

[中文](wave_travel_times.zh.md) | English

## What it does

By default travel times are computed along rays. With `inv.travel_times: waves` the phase travel times and their derivatives are those of the wave itself, which also passes around a small body, so that such bodies come out less weak.

## When to use it

- You want to interpret bodies up to about two wavelengths wide. For larger ones rays give nearly the same, in less time.
- Not with `data.topography`, and not for group travel times, which are always those of rays.

How much rays miss:

## Anomalies about as small as the wavelength

By default the inversion assumes that a wave travels along a thin ray. A real wave also passes around a small body, and the delay fades behind it. The table gives the delay of the phase as a share of the delay along the ray, for a circular anomaly 5 % slower than its surroundings and halfway between the stations. It comes from the exact solution for a wave on a phase-velocity map (two-dimensional; without conversion to other modes):

| Diameter of the anomaly | Path of 4 wavelengths | 6 wavelengths | 10 wavelengths |
|---|---|---|---|
| 0.5 wavelength | 30 % | 25 % | 19 % |
| 1 wavelength | 63 % | 51 % | 39 % |
| 2 wavelengths | 116 % | 100 % | 78 % |

Bodies up to about one wavelength therefore come out too weak, more so on longer paths. The tests supplied with SWANT do not show this: the checkerboard and the averaging kernels use the travel times of the inversion, and those of the synthetic examples are computed along straight rays, so they look better than real data would at this scale.

## How to run it

```yaml
inv:
  travel_times: waves
```

```bash
swant inv -c my.yaml
swant checker -c my.yaml --size 2 --waves
```

`swant maps`, `swant lcurve`, `swant checker`, `swant resolution` and `swant joint` follow the same setting. `--waves` tests cells with waves whatever the setting is ([Checkerboard](checkerboard.md)).

## What to look at

- `4_inv/log.txt`: the iterations begin with rays and go on with waves; `end of the iterations` says whether they converged.
- `4_inv/figures/slices.png` against that of a run with rays (use another `output_dir`, or keep a copy of `4_inv`): large structures should agree, small ones become stronger.
- `4_inv/figures/residuals.png`: with waves the residual of a pair cannot exceed half a cycle, so a wrong cycle count does not show in it. Check the cycle counts in `3_disp` first.

## Limits

`inv.travel_times: waves` computes the waves around such bodies ([section 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)). The table compares the two on travel times of simulated waves (SPECFEM2D): 64 stations on 18 × 18 km, circular bodies with Vs and Vp 5 % lower down to 2 km, measurement errors of 0.012 periods, one phase-velocity map per frequency. The numbers are the mean velocity change inside the body divided by the true one.

| Diameter of the body | Rays, weight 0.15 | Waves, weight 0.15 | Rays, weight 0.05 | Waves, weight 0.05 |
|---|---|---|---|---|
| 0.5 wavelength | 0.28 | 0.45 | 0.30 | 0.68 |
| 0.8 wavelength | 0.48 | 0.64 | 0.50 | 0.79 |
| 1 wavelength | 0.54 | 0.66 | 0.58 | 0.77 |
| 1.7 wavelengths | 0.76 | 0.81 | 0.77 | 0.85 |
| 2.5 wavelengths | 0.80 | 0.83 | 0.81 | 0.87 |

What is still missing with waves is mostly taken away by the smoothing: a smaller weight brings more of it back, which it hardly does with rays. In the 3-D inversion of the same times at 0.5–2 Hz (weight 0.15) the Vs change of a body 1.8 km wide, 0.4–2.2 wavelengths, came back as 0.17 with rays and 0.47 with waves, that of one 3.7 km wide as 0.46 and 0.58.

There is a limit that no calculation overcomes. A body much smaller than the wavelength scatters in proportion to its area times its velocity change. In the array above, at 1 Hz (1908 paths), a small strong and a wider weak body with the same product could not be told apart below about 0.3 wavelengths, though a body 5 % slower was detectable down to about 0.2. Only higher frequencies, or more and more accurate travel times, go further.

It costs time and memory. With 8 cores `swant inv` of a line of 81 stations (11,040 travel times) took 25 min instead of 5, and at most 6.6 instead of 0.9 GB; for 100 stations over an area (21,812 travel times, 81 × 81 nodes) an iteration took about 5 min instead of 1.5, and at most 17 instead of 2.7 GB. It is worth it where bodies up to about two wavelengths wide matter; for larger ones rays give nearly the same.

## See also

- Principle: [methods section 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)
- Settings: `inv.travel_times` in [Parameters](../parameters.md#inv-step-4)
