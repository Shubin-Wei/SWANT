# Radial anisotropy

[中文](joint.zh.md) | English

Rayleigh waves feel mostly Vsv, Love waves Vsh. Where the two differ (radial anisotropy), only an inversion of both waves together shows it. This example has two such areas.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: correlations as SAC files, ZZ, TT and RR of 36 stations, 2 % noise | 9 min | 0.7 GB | 0.1 GB |

## Run it

```bash
bash examples/methods/joint/run.sh /path/to/joint 8
```

The layers and structures are those of the [quick example](quick.md#the-true-model). Vsh is 10 % higher than Vsv in one circular area, over the basin, and 10 % lower in another, across the fault zone, both from the surface to 1 km. The correlations are computed from theory by `examples/methods/joint/make_correlations.py` and read as SAC files, as in [correlations computed elsewhere](existing_correlations.md).

Settings that differ from those of `swant init`, all in `run.sh`: `disp.fmax_hz: 4`, above which the ridge of the F-J spectrum breaks up (`3_disp/figures/fj_reference.png`); `inv.grid_km: 0.7`, a third of the station spacing, instead of the finer automatic grid; `plots.dpi: 150` to save time.

## Result

![Joint inversion: fit, Vsh/Vsv at depth, true and recovered Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*(a) Misfit of the travel times of each wave inverted alone, of both with one Vs, and of both with Vsv and Vsh/Vsv. (b) Vsh/Vsv against depth, medians of the two areas and of the rest. (c–h) True and recovered Vsh/Vsv.*

- One Vs cannot fit both waves (a). With Vsh/Vsv free, the misfit is nearly that of each wave alone. This is the evidence for anisotropy; look at it before the maps.
- Both areas are in the right place with the right strength down to 0.3 km (b, f). Below, the ratio is less well resolved: the +10 % fades and the −10 % reaches too deep.
- `swant joint` may print `NOT CONVERGED` for the part with one Vs: a single Vs cannot fit both waves, and some nodes reach the limits of Vs.
- Outside the two areas the ratio differs from 1 by up to 0.03, which is why such small values should not be interpreted.

## See also

- [Invert Rayleigh and Love waves together](../howto/joint_inversion.md)
- [Methods 6b](../methods/6b_joint_inversion.md)
- [Love waves and Vsh](love.md)
