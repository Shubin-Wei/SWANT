# 6. Reruns and exports

[中文](6_reruns.zh.md) | English

## From which step to rerun

Use this table to find the first step to rerun after changing settings, then run the dependent steps through the required result.

| Changed settings | Rerun from |
|---|---|
| Raw records, station table, channel, response, sampling rate, newly included uncleaned dates or stations | `swant clean` |
| Correlation band outside the response-removal prefilter | `swant clean` |
| Selected dates/stations within already cleaned data, any `cc.*` processing setting (within the removed response band, if applicable) | `swant cc` |
| Velocity range alone, `data.array`, `disp.*` or its reference file | `swant disp` (`swant figures --steps cc` updates the velocity guides of the CC figures) |
| `inv.vp_vs_ratio` with `disp.reference: model` or `disp.higher_mode_model` | `swant disp` |
| Other `inv.*` settings or starting-model input | `swant inv` |
| Checker pattern size, depth reversal, amplitude or noise | `swant checker` |
| Number of nodes of the averaging kernels (`--nodes`) | `swant resolution` |
| `plots.*` | Nothing: `swant figures` draws the figures again |
| `cores` | New value applies on subsequent runs |

## Input files changed afterwards

A step refuses results that no longer belong to their inputs. For the station table, the response files and the reference and starting models it compares the contents. The raw records, and correlations read from files (`correlations.folder`), are too large for that: it compares the size and modification time of every file used, listed in `input_files.csv` of `1_clean/data` or `2_cc/data`, as make, rsync and git do. A file rewritten with the same size and time is therefore not noticed, and one only touched or copied anew counts as changed; `swant clean` then reads again only the days it belongs to. Files that were added or are gone are mentioned in the log and the results are used; when the whole folder is gone (moved to an archive), nothing is compared.

## When a step stops

Clean and CC reuse eligible completed days. Reruns replace step figures and results, append to the log and update `params.yaml`. Save earlier results before comparing settings. Success is marked by `status: finished` and `done in ...`. If a step stops, inspect its log and rerun. The results are complete before the figures are drawn: when only the figures fail, the command says so and ends with exit status 3 (1 for any other error), later steps use the results, and `swant figures` draws the figures once the cause is removed. Worker exits report a signal or exit code and, during cleaning, the affected station-days. If `dmesg` confirms an out-of-memory kill, reduce `cores` before retrying.

## After an update of SWANT

Single messages, what they mean and what to do: [Troubleshooting](../troubleshooting.md).

A step that uses results made by another version of SWANT says so in its log and uses them. Whether to run the earlier steps again depends on what changed: see the release notes.

## Two runs at the same time

A step refuses to start while another run writes its folder, recomputes results it needs, or reads results it would replace, and names that run and its process number (PID). Runs that only read the same results, such as two checkerboards of different size, go side by side. `swant figures` counts as reading; a second one on the same step has to wait. Nothing has to be cleaned up after a run that was killed: start the step again.

## Export and redraw

```bash
swant export-sac -c my.yaml -o sac      # the stacked correlations as SAC files
swant figures -c my.yaml                # the figures of all finished steps again
swant figures -c my.yaml --steps inv    # only those of swant inv
```

`swant figures` draws from the result files, so it takes seconds to minutes, changes no result and replaces the figures in place. Use it after a change of `plots.*` (depths of the slices, colour range of the sections, relief, resolution). Copy the folder `figures` first to keep the earlier ones. A step whose results are out of date is left as it is and named.

See [parameters](../parameters.md) for settings and diagnostics, and [methods](../methods.md) for the assumptions and limits.
