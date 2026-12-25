# Start from correlations computed elsewhere

[中文](existing_correlations.zh.md) | English

## What it does

Published data sets often hold correlations, not records. `swant cc` can read them from SAC files, one per station pair, and the later steps are the same.

## When to use it

- A data set gives correlations and not records, or you have computed them with another program.
- Not when you have the records: `swant cc` then also gives the sub-stacks, from which the errors of the velocities come.

## How to run it

1. Check that the files hold what is needed: both station positions, the lag of the first sample and one component per folder ([Input files](../files.md#correlations-computed-elsewhere)).
2. Find out what the files contain: the cross-correlation C, −C, its time derivative dC/dt, or −dC/dt, the empirical Green's function. The paper or manual of the data set says so. A wrong choice shifts every travel time by a quarter or half a period, and SWANT does not guess.
3. Write the configuration, then set `correlations.convention` in it:

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

4. Start with the correlations; there is no `swant clean`:

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

For Love waves add `--wave love`, give the transverse correlations (TT) to `--correlations` and the radial ones (RR) to `correlations.folder_rr`.

## What to look at

Look at the log of `swant cc` and at `2_cc/figures/phase_convention.png`: the program measures the phase shared by all pairs and compares it with the convention you stated. A WARNING means that the data show another one; check the source of the data and correct the setting. The log also says when the data do not decide.

How the check works is in [methods section 3](../methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder). After it, look at the figures of `2_cc` and `3_disp` as in the [tutorial](../tutorial/2_correlate.md).

## Limits

- There are no sub-stacks: no jackknife errors of c and U, `disp.max_jackknife_rel` is left out, and there are no figures over time. Processing before the correlation (whitening, response) cannot be checked. A derivative made by differences keeps the phase but damps high frequencies, sin(ωΔt)/(ωΔt) for central ones, and this stays in C: with little left near half the sampling rate, c moves slightly. Love waves without the RR correlations have no F-J reference ([section 5b](../methods/5b_love_waves.md)): `disp.reference` must then be `model` or `file`.
- A wrong convention is an error of 12 % in the phase velocity for a quarter of a period at 2 wavelengths, 5 % at 5 wavelengths, and twice that for half a period.
- The check needs a clear fundamental mode and at least 20 pairs 2–7 wavelengths long. Otherwise it does not decide, and the velocities rest on what you stated.

## See also

- Example: [Correlations computed elsewhere](../examples/existing_correlations.md)
- Example with correlations read from SAC files: [Joint inversion](../examples/joint.md)
- What the files must hold: [Input files](../files.md#correlations-computed-elsewhere)
- Settings: [Parameters](../parameters.md#correlations-instead-of-step-1)
- Data sets it was tried on: [What has been tested](../tests.md)
