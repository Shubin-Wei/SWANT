# Existing correlations

[中文](existing_correlations.zh.md) | English

Many open data sets give correlations instead of records. `swant cc` reads them from SAC files, one per pair of stations; the later steps are those of the tutorial, and `swant clean` is not needed.

![One pair as C and as −dC/dt, and the velocity error with the right and the wrong convention](../figures/gallery/existing_correlations.svg)

*Left: one pair as the correlation C and as −dC/dt, a quarter of a period apart. Right: error of the phase velocities (median and 16–84 %) when the convention in the configuration is right and when it is wrong.*

## Commands

```bash
swant init -o my.yaml --correlations sac --stations stations.txt --out output
```

State what the files contain, according to the description of the data:

```yaml
correlations:
  convention: minus_dC/dt       # C, minus_C, dC/dt or minus_dC/dt (the empirical Green's function)
```

```bash
swant cc   -c my.yaml
swant disp -c my.yaml
swant inv  -c my.yaml
```

For Love waves add `--wave love`, give the transverse correlations (TT) with `--correlations` and the radial ones (RR) in `correlations.folder_rr`. The header fields the files need are listed in [Files](../files.md#correlations-computed-elsewhere).

The example writes the correlations of the [two-minute example](../installation.md#a-two-minute-example) as SAC files and reads them again (1 min with 8 cores):

```bash
bash examples/methods/existing_correlations/run.sh ../swant_quick ../swant_existing 8
```

## Notes

- A wrong convention shifts every travel time by a quarter or half a period, and the curves still look smooth. A quarter period changes the phase velocity by 5 % on paths of five wavelengths and by 12 % at two. In the example the files hold −dC/dt. The median error is 0.6 % with this setting and 13 % with `dC/dt`, which is half a period off.
- `swant cc` compares the phase of the data with the convention and prints a `WARNING` when they disagree. It needs at least 20 pairs 2–7 wavelengths long.
- Stacked files hold no sub-stacks, so there are no jackknife errors.

[Manual](../manual/3_correlation.md) · [Parameters](../parameters.md#correlations-instead-of-step-1)
