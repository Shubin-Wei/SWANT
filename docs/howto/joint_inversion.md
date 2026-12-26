# Invert Rayleigh and Love waves together

[中文](joint_inversion.zh.md) | English

`swant joint` inverts the phase travel times of both waves together. It finds one Vs for both, and then Vsv and the ratio γ = Vsh/Vsv at every node, a measure of radial anisotropy.

![Joint inversion: fit, Vsh/Vsv at depth, true and recovered Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*Synthetic array: the fit of both waves, the recovery of Vsh/Vsv with depth, and the true and the recovered ratio.*

## When to use it

- You want Vsv, Vsh or radial anisotropy.
- `swant inv` is finished for [both waves](love_waves.md), and the azimuths of the horizontal channels [have been checked](azimuths.md).

## Run it

In both configurations `inv.data` must be `phase`, and `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` must be the same. Name the Love configuration in that of the Rayleigh waves:

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint   -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

Grid, depths, starting model and smoothing are those of the Rayleigh waves. Run `swant joint` again after a new `swant inv` of either wave.

## Look at the result

Look first whether the data need anisotropy, and only then at the map of the ratio:

1. **`5_joint/figures/fit.png`** compares three fits at each period: each wave alone, one Vs for both, and Vsv with γ. If one Vs fits nearly as well as each wave alone, the data do not need anisotropy.
2. If one Vs fits clearly worse, look at the sign of the mean residuals. Negative for Rayleigh and positive for Love waves means Vsh > Vsv; the reverse means Vsh < Vsv. With γ the fit should return to that of each wave alone.
3. **`5_checker_joint_2km/figures/recovery.png`** shows how much of an anomaly of γ is recovered at each depth, and how much of one in Vsv is taken for γ.
4. **`5_joint/figures/anisotropy.png`** is the map of γ. Read it where both waves have data and the checkerboard is recovered.

If one wave still fits badly with γ, check its measurements first: higher modes, cycle counts, azimuths.

## Notes

Small departures of γ from 1 have other causes than anisotropy. Do not interpret:

- values within 3 % of 1, or within 6 % when Vp/Vs and density are not known independently;
- values within about 9 % of 1 when most of the noise comes from one narrow sector;
- the top of slow basins near the surface, and the deepest nodes;
- places crossed by one kind of wave only (dashed outline in the figure);
- highs and lows that come and go with `joint.gamma_weight` or `inv.weight`. Repeat the inversion with other values.

Thin layers of different velocity also give Vsh > Vsv, so γ alone does not prove aligned minerals or cracks.

## See also

- Example: [Vsv and Vsh/Vsv](../examples/joint.md)
- Method: [Methods 6b](../methods/6b_joint_inversion.md)
- Settings: [Parameters](../parameters.md#joint-swant-joint); files: [Output files](../files.md#5_joint)
