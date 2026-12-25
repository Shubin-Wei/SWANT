# Correlations computed elsewhere

[中文](existing_correlations.zh.md) | English

Many data sets hold correlations, not records. This example reads SAC files of empirical Green's functions, −dC/dt, as another program may write them, and shows what happens when the sign is stated wrongly.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the correlations of the [quick example](quick.md), exported as SAC files | 1 min | 0.5 GB | 0.05 GB |

## Run it

After the quick example:

```bash
bash examples/methods/existing_correlations/run.sh /path/to/quick /path/to/existing 8
```

The commands for files of your own are these:

```bash
swant init -o my.yaml --correlations /path/to/sac --stations stations.txt --out output
# set correlations.convention in my.yaml: C, minus_C, dC/dt or minus_dC/dt
swant cc   -c my.yaml
swant disp -c my.yaml
```

The script does this twice for the same files, once with the right convention, `minus_dC/dt`, and once with `dC/dt`.

## What you should see

![One pair as C and as −dC/dt; errors of the phase velocities with the right and the wrong convention](../../examples/methods/existing_correlations/figures/existing_correlations.png)

*(a) One pair as the correlation C and as −dC/dt: a quarter of a period apart. (b) Error of the phase velocities, median and 16–84 %: from the records, from the files with the right convention (the two lines coincide), and with the wrong one.*

- With the right convention the files give the same velocities as the records: median error −0.55 % for both, 4274 values against 4275.
- With the wrong sign the velocities come out 13 % too fast (median), and only 2726 are left. The curves are still smooth, and nothing in them looks wrong.
- `swant cc` notices it: it prints a WARNING, and `2_cc/figures/phase_convention.png` shows which convention the data follow.

## What not to trust

- A convention that is guessed. Look it up in the paper or manual of the data set, and compare with the figure above.
- Errors of the velocities: files without sub-stacks give none, so `sigma_kms` is empty.

**See also**: [Start from correlations computed elsewhere](../howto/existing_correlations.md) · [methods section 3](../methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder) · [Vsv and Vsh/Vsv](joint.md)
