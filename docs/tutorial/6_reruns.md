# 6. Reruns and exports

[中文](6_reruns.zh.md) | English

## From which step to rerun

After you change a setting, run the first step that depends on it and then the later ones.

| Changed | Rerun from |
|---|---|
| Records, station table, channels, response, sampling rate, new days or stations | `swant clean` |
| `cc.*`, or fewer days or stations | `swant cc` |
| A correlation band beyond the one kept when the response was removed | `swant clean` |
| Velocity range, `data.array`, `disp.*`, the reference file | `swant disp` |
| `inv.*`, the starting model | `swant inv` |
| `inv.vp_vs_ratio` with `disp.reference: model` or `disp.higher_mode_model` | `swant disp` |
| Size, depth or amplitude of the checkerboard | `swant checker` |
| `plots.*` | nothing; `swant figures` redraws |

A rerun replaces the results and figures of the step. To compare two settings, use another `output_dir` or copy the folder first.

When an input or an earlier result has changed, a later step stops and names the step to repeat.

## Continue after an interruption

Run the same command again. `swant clean` and `swant cc` keep the days that are finished. A finished step prints `done in ...` and has `status: finished` in `params.yaml`.

If only the figures failed, the results are complete, and `swant figures` draws them later. If the system stopped the run for lack of memory, lower `cores`.

## Two runs at the same time

Runs that only read the same results can go side by side, for example two checkerboards of different size. A step that would change results in use does not start and names the other run.

## After an update

Results of an earlier version can still be used. The [release notes](../changelog.md) say when a step should be repeated.

## Export and redraw

```bash
swant export-sac -c my.yaml -o sac      # stacked correlations as SAC files
swant figures -c my.yaml                # redraw the figures of all steps
swant figures -c my.yaml --steps inv    # only those of swant inv
```

`plots.*` sets the depths of the slices, the colour range, the relief and the resolution of the figures. Models and measurements are plain tables and HDF5 files, described in [Files](../files.md), and can be read with the [Python functions](../api.md).
