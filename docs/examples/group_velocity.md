# Group velocities in the inversion

[中文](group_velocity.zh.md) | English

`swant disp` measures group velocities too. This example inverts them alone, and together with the phase velocities, and compares the three models with the truth.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the measurements of the [quick example](quick.md) | 1.5 min | 0.4 GB | 0.3 GB |

## Run it

After the quick example:

```bash
bash examples/methods/group_velocity/run.sh /path/to/quick /path/to/group_velocity 8
```

The setting is `inv.data`: `phase` (the default), `group` or `both`. The script also gives all three runs the same grid, depth nodes and starting model, those of the phase velocities, so that only the data differ.

## Result

![Models from phase velocities, group velocities and both against the truth](../../examples/methods/group_velocity/figures/group_velocity.png)

*(a, b) Correlation with the true Vs perturbation, and share of its amplitude, at each depth. (c–j) The true perturbation and the three models at two depths.*

Phase velocities alone give the better model here (r 0.65–0.83 against 0.18–0.70), because there are more of them and each is more accurate. Adding group velocities recovers a little more of the amplitude at 0.2–0.4 km. Before you prefer `both` for your data, compare the residuals of the two kinds in `4_inv/log.txt`.

## See also

- [Background, chapter 3](../basics/3_phase_and_group.md)
- [Methods 5](../methods/5_dispersion.md)
- [Methods 6](../methods/6_inversion.md)
- [Parameters](../parameters.md#inv-step-4)
