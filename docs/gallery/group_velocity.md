# Group velocities

[中文](group_velocity.zh.md) | English

`swant disp` measures phase and group velocities; the inversion uses the phase velocities. With `inv.data` it uses the group velocities, or both.

![Vs from phase velocities, from group velocities and from both](../figures/gallery/group_velocity.svg)

*Vs at two depths from phase velocities, from group velocities and from both. Structures that appear in all three are supported by both kinds of data.*

## Commands

```yaml
output_dir: output_group        # a copy of output/ with 1_clean, 2_cc and 3_disp
inv:
  data: group                   # phase (default), group or both
```

```bash
mkdir -p output_group
cp -r output/{1_clean,2_cc,3_disp} output_group/
swant inv -c group.yaml         # a copy of my.yaml with the settings above
```

The example does this for `group` and `both`, on the grid and with the starting model of the first run (1.5 min with 8 cores):

```bash
bash examples/methods/group_velocity/run.sh ../swant_quick ../swant_group 8
```

## Notes

- Group velocities need no reference curve and no count of cycles. They are useful where no reference curve can be found.
- Phase velocities are more accurate: in the records of the [dense array](dense_array.md) their median error is 0.17 %, that of the group velocities 1.0 %.
- At the same period the group velocity senses shallower ground.
- `4_inv/data/residuals.csv` gives the residuals of both kinds for every period. When the group velocities fit much worse, keep `phase`.

[Comparison with the true model](../validation/synthetic.md#group-velocities) · [Manual](../manual/5_dispersion.md) · [Parameters](../parameters.md#inv-step-4)
