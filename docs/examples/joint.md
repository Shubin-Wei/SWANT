# Vsv and Vsh/Vsv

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

## What you should see

![Joint inversion: fit, Vsh/Vsv at depth, true and recovered Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*(a) Misfit of the travel times of each wave inverted alone, of both with one Vs, and of both with Vsv and Vsh/Vsv. (b) Vsh/Vsv against depth, medians of the two areas and of the rest. (c–h) True and recovered Vsh/Vsv.*

The first part of `swant joint` (one Vs for both waves) may end with `NOT CONVERGED: ... the bounds of Vs leave no update that lowers the objective`: one Vs cannot fit both waves, and some nodes have reached `inv.vs_min_kms` or `inv.vs_max_kms`.

- One Vs cannot fit both waves (a). With Vsh/Vsv free, the misfit is nearly that of each wave alone. This is the evidence for anisotropy; look at it before the maps.
- Both areas are in the right place with the right size, to 0.03, down to 0.3 km (b, f).

## What not to trust

- Vsh/Vsv below 0.3 km. The +10 % fades from 0.4 km on (g) and is gone at 0.75 km. The −10 % looks right down to 0.75 km but goes on below 1 km, where the true model has no anisotropy (h).
- Differences of a few percent. Outside the areas the ratio is off by up to 0.03 where it should be 1: thin layers that the waves cannot resolve look like anisotropy. With the narrower band of the quick example (up to 2 Hz) this error grows to about 0.1 at the surface, as large as the anisotropy itself.

**See also**: [Invert Rayleigh and Love waves together](../howto/joint_inversion.md) · [methods section 6b](../methods/6b_joint_inversion.md) · [Love waves and Vsh](love.md)
