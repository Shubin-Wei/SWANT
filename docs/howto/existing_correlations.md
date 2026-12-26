# Start from existing correlations

[中文](existing_correlations.zh.md) | English

Many open data sets give correlations instead of records. `swant cc` can read them from SAC files, one per pair, and the later steps run as usual.

## When to use it

- A data set gives only correlations.
- The correlations were computed with another program.

If you have the records, compute the correlations with SWANT: the sub-stacks it keeps give the errors of the velocities.

## Run it

1. Check that the files hold the positions of both stations and the lag of the first sample, with one component per folder ([Input files](../files.md#correlations-computed-elsewhere)).
2. Find out from the paper or the description of the data what the files contain: the correlation C, −C, its derivative dC/dt, or −dC/dt (the empirical Green's function).
3. Write a configuration and set `correlations.convention` in it:

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

4. Start with the correlations; `swant clean` is not needed:

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

For Love waves add `--wave love`, give the transverse correlations (TT) with `--correlations` and the radial ones (RR) in `correlations.folder_rr`.

## Look at the result

`swant cc` compares the phase shared by all pairs with the convention you gave, in its log and in `2_cc/figures/phase_convention.png`. A `WARNING` means that the data look like another convention: check the source of the data and correct the setting.

## Notes

- The convention matters. A wrong one shifts every travel time by a quarter or half a period, which changes the phase velocity by 5–12 % at 5 to 2 wavelengths for a quarter period, and twice that for half a period.
- The comparison needs a clear fundamental mode and at least 20 pairs 2–7 wavelengths long. With fewer, the log says that it cannot tell.
- Without sub-stacks there are no jackknife errors, and `disp.max_jackknife_rel` has no effect.
- For Love waves the F-J spectrum needs both TT and RR. With TT alone, set `disp.reference` to `model` or `file`.

## See also

- Example: [Start from existing correlations](../examples/existing_correlations.md)
- How the convention is checked: [Methods 3](../methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder)
- Settings: [Parameters](../parameters.md#correlations-instead-of-step-1)
