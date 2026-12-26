# Existing correlations

[中文](existing_correlations.zh.md) | English

Many open data sets give correlations instead of records. `swant cc` reads them from SAC files, one per pair, and the later steps run as usual, for either wave.

## When to use it

- A data set gives only correlations.
- The correlations were computed with another program.

If you have the records, compute the correlations with SWANT: the sub-stacks it keeps give the errors of the velocities.

## Steps

1. Check that the files hold the positions of both stations and the lag of the first sample, with one component per folder ([Input files](../files.md#correlations-computed-elsewhere)).
2. Find out from the paper or the description of the data what the files contain: the correlation C, −C, its derivative dC/dt, or −dC/dt (the empirical Green's function).
3. Write a configuration:

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

   and state the content of the files in it, here −dC/dt; the other values are `C`, `minus_C` and `dC/dt`:

   ```yaml
   correlations:
     convention: minus_dC/dt
   ```

4. Begin with the correlations; `swant clean` is not needed:

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

Then go on with [the tutorial of your method](../tutorial.md) where it inverts. For Love waves add `--wave love`, give the transverse correlations (TT) with `--correlations` and the radial ones (RR) in `correlations.folder_rr`; the [joint inversion](joint.md) shows both.

## Read the result

`swant cc` compares the phase shared by all pairs with the convention you gave, in its log and in `2_cc/figures/phase_convention.png`. A `WARNING` means that the data look like another convention: check the source of the data and correct the setting.

- A wrong convention shifts every travel time by a quarter or half a period. A quarter period changes the phase velocity by 5 % on paths of 5 wavelengths and 12 % at 2; half a period changes it twice as much.
- The comparison needs a clear fundamental mode and at least 20 pairs 2–7 wavelengths long. With fewer, the log says that it cannot tell.
- Without sub-stacks there are no jackknife errors, and `disp.max_jackknife_rel` has no effect.
- For Love waves the F-J spectrum needs both TT and RR. With TT alone, set `disp.reference` to `model` or `file`.

## Compared with the true velocities

The example exports the correlations of the [quick start](../quickstart.md) as SAC files of −dC/dt and reads them twice, with the right convention and with a wrong one (1 min on 8 cores, 0.5 GB of memory):

```bash
bash examples/methods/existing_correlations/run.sh ../swant_quick ../swant_existing 8
```

![One pair as C and as −dC/dt; errors of the phase velocities with the right and the wrong convention](../../examples/methods/existing_correlations/figures/existing_correlations.png)

*(a) One pair as the correlation C and as −dC/dt: a quarter of a period apart. (b) Error of the phase velocities, median and 16–84 %: from the records, from the files with the right convention (the two lines coincide), and with the wrong one.*

With the right convention the files give the velocities of the records, with a median error of 0.6 %. With the wrong one the median error is 13 %, although the curves are still smooth, and a third fewer values pass the quality control.

## See also

- How the convention is checked: [Methods 3](../methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder)
- Settings: [Parameters](../parameters.md#correlations-instead-of-step-1)
