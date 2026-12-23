# Correlations computed elsewhere (optional)

[中文](existing_correlations.zh.md) | English

Published data sets often hold correlations, not records. `swant cc` can read them from SAC files, one per station pair, and the later steps are the same.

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

Look at the log of `swant cc` and at `2_cc/figures/phase_convention.png`: the program measures the phase shared by all pairs and compares it with the convention you stated. A WARNING means that the data show another one; check the source of the data and correct the setting. The log also says when the data do not decide.

For Love waves add `--wave love`, give the transverse correlations (TT) to `--correlations` and the radial ones (RR) to `correlations.folder_rr`.

There are no sub-stacks, so the velocities have no error and the criterion `disp.max_jackknife_rel` is left out. The principles and the check of the convention are in [methods section 3](../methods/3_correlation.md#correlations-computed-elsewhere-correlationsfolder), the settings in [Parameters](../parameters.md#correlations-instead-of-step-1).
