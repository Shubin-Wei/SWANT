# The reference curve

[中文](reference.zh.md) | English

`swant disp` counts the cycles of the phase with the help of a reference curve. The example measures the quick example three times: with the curve from the F-J spectrum (the default), with a curve that is up to 20 % too fast around 1.2 Hz, and with a 1-D model as the reference.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the correlations of the [quick example](quick.md) | 40 s | 0.5 GB | 0.3 GB |

## Run it

After the quick example:

```bash
bash examples/methods/reference/run.sh /path/to/quick /path/to/reference 8
```

The wrong curve is made by `make_wrong.py`, as if a wrong ridge had been picked. The 1-D model is `4_inv/data/start_model.csv` of the first inversion, as [Set or update the reference curve](../howto/reference.md) describes.

## Result

![Three reference curves against the group velocities, and the errors measured with them](../../examples/methods/reference/figures/reference.png)

*(a–c) The reference (red) and the phase velocities that follow from the measured group velocities (black), with the difference allowed (grey). (d–f) Error of every phase velocity measured with it.*

SWANT draws (a–c) itself, as `3_disp/figures/reference_check.png`. The red curve should stay in the grey band. The wrong one leaves it around 1.2 Hz, and `swant disp` prints a warning.

- With the wrong curve 2683 phase velocities remain of 4275, because values with a doubtful cycle count are rejected. When many pairs are rejected as `cycle_ambiguous`, check the reference first.
- The 1-D model does as well as the F-J curve: 4299 values with a median error of 0.53 %.

## See also

- [Set or update the reference curve](../howto/reference.md)
- [Methods 4](../methods/4_reference.md)
- [Background, chapter 3](../basics/3_phase_and_group.md)
