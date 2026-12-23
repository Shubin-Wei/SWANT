# 6. Reruns, exports and troubleshooting

[中文](6_reruns.zh.md) | English

## From which step to rerun

Use this table to find the first step to rerun after changing settings, then run the dependent steps through the required result.

| Changed settings | Rerun from |
|---|---|
| Raw records, station table, channel, response, sampling rate, newly included uncleaned dates or stations | `swant clean` |
| Correlation band outside the response-removal prefilter | `swant clean` |
| Selected dates/stations within already cleaned data, any `cc.*` processing setting (within the removed response band, if applicable) | `swant cc` |
| Velocity range alone, `disp.*` or its reference file | `swant disp` (redraw CC figures to update velocity guides) |
| `inv.vp_vs_ratio` when used by a model reference | `swant disp` |
| Other `inv.*` settings or starting-model input | `swant inv` |
| Checker pattern size, depth reversal, amplitude or noise | `swant checker` |
| Number of nodes of the averaging kernels (`--nodes`) | `swant resolution` |
| `plots.*` | Redraw CC or rerun the corresponding step if figures need updating |
| `cores` | New value applies on subsequent runs |

## When a step stops

Clean and CC reuse eligible completed days. Reruns replace step figures and results, append to the log and update `params.yaml`. Save earlier results before comparing settings. Success is marked by `status: finished` and `done in ...`. If a step stops, inspect its log and rerun. Worker exits report a signal or exit code and, during cleaning, the affected station-days. If `dmesg` confirms an out-of-memory kill, reduce `cores` before retrying.

## Export and redraw

To export stacked correlations as SAC or redraw CC figures in a separate folder, run:

```bash
swant export-sac -c my.yaml -o sac
python -m swant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

See [parameters](../parameters.md) for settings and diagnostics, and [methods](../methods.md) for the assumptions and limits.
