# The reference curve: right, wrong, from a model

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

## What you should see

![Three reference curves against the group velocities, and the errors measured with them](../../examples/methods/reference/figures/reference.png)

*(a–c) The reference (red) and the phase velocities that follow from the measured group velocities (black), with the difference allowed (grey). (d–f) Error of every phase velocity measured with it.*

With the wrong curve `swant disp` prints a WARNING that the reference disagrees with the measured group velocities. SWANT draws (a–c) itself, as `3_disp/figures/reference_check.png`.

- The red curve must stay in the grey band. The wrong one leaves it by 20.8 % at 1.2 Hz, where 6.9 % are allowed.
- The wrong curve costs data more than accuracy: 2683 phase velocities are left of 4275, because the quality control rejects most of the values whose cycle count is doubtful. The median error of those left is 0.71 instead of 0.59 %; 0.6 % of them are off by more than 5 % (e), instead of 0.1 %.
- The 1-D model does as well as the F-J curve: 4299 values, 0.53 %.

## What not to trust

- A smaller number of measurements without a look at the reason. Check the reference first when many pairs are rejected as `cycle ambiguous`.
- The check at frequencies without the black curve: nothing is compared there, and a reference that is wrong at the lowest frequencies can pass.

**See also**: [Set or update the reference curve](../howto/reference.md) · [methods section 4](../methods/4_reference.md) · [basics, page 3](../basics/3_phase_and_group.md)
