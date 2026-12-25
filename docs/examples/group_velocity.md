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

## What you should see

![Models from phase velocities, group velocities and both against the truth](../../examples/methods/group_velocity/figures/group_velocity.png)

*(a, b) Correlation with the true Vs perturbation, and share of its amplitude, at each depth. (c–j) The true perturbation and the three models at two depths.*

- Group velocities alone give the poorer model: r 0.18–0.70 against 0.65–0.83 with phase velocities. There are fewer of them (370 travel times against 872), and each is less accurate.
- Both together are about as good as phase velocities alone: more of the amplitude at 0.2–0.4 km (68–73 instead of 60–63 %), a lower correlation at the surface (0.74 instead of 0.80).

## What not to trust

- Group velocities alone at depth. Their errors are larger than those of phase velocities, about 1 instead of 0.2 % in the [full examples](../accuracy.md#dispersion-swant-disp).
- A gain from `both` that you have not seen. Compare the residuals of the two kinds in `4_inv/log.txt`, and the models, before you prefer it.

**See also**: [basics, page 3](../basics/3_phase_and_group.md) · [methods section 5](../methods/5_dispersion.md) · [methods section 6](../methods/6_inversion.md) · [Parameters](../parameters.md#inv-step-4)
