# Joint inversion of Rayleigh and Love waves (optional)

[中文](joint_inversion.zh.md) | English

`swant joint` inverts the phase travel times of both waves together: first for one Vs, then for Vsv and the ratio Vsh/Vsv at every node, which measures radial anisotropy.

## Before you start

- Run steps 0 to 4 for both waves, each with its own configuration and output folder ([Love waves](love_waves.md)).
- In both configurations `inv.data` is `phase`, and `data.array`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` are the same.
- Check the azimuths of the horizontal components once more. A wrong azimuth mixes Rayleigh into Love waves, and the fit does not show it.

## Run it

In the configuration of the Rayleigh waves, name that of the Love waves:

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

The grid, depths, starting model and smoothing of Vs are those of the Rayleigh waves. After running `swant inv` of either wave again, run `swant joint` again; its log warns when the Love waves were inverted with the depth nodes and starting model of an earlier inversion of the Rayleigh waves. The checkerboard runs the joint inversion three times on an areal array and twelve times on a line.

## Look at the results in this order

1. **`5_joint/figures/fit.png`, `data/fit.csv`** — Does one Vs fit both waves nearly as well as each wave is fitted alone? Then the data do not ask for anisotropy, and you can stop here. How to read the table is in [methods section 6b](../methods/6b_joint_inversion.md#is-anisotropy-needed-reading-fitcsv-and-fitpng).
2. **`5_checker_joint_<size>km/figures/recovery.png`** — How much of an anomaly of Vsh/Vsv comes back at each depth, and how much of one of Vsv appears as Vsh/Vsv?
3. **`5_joint/figures/anisotropy.png`** — Read it only where both waves have data, and leave out what is listed in [what not to interpret](../methods/6b_joint_inversion.md#what-not-to-interpret): small deviations from 1, the deepest nodes, the top of shallow basins.
4. **`5_joint/log.txt`** — From which depths does Vsh/Vsv at each node come? Below the depth where these centres stop, the values repeat those above ([how deep the ratio can be read](../methods/6b_joint_inversion.md#how-deep-the-ratio-can-be-read)).
5. **Other weights** — Run it again with several values of `joint.gamma_weight` and `inv.weight` and interpret only what stays.
