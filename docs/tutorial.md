# Tutorial: from records to a 3-D model

[中文](tutorial.zh.md) | English

The main line takes you from continuous records to a 3-D Vs model and tells, after each step, which figures to look at and what to do when they do not look right. Single methods that branch off from it have [pages of their own](howto.md). To see the program work on small synthetic data first, use the [quick start](quickstart.md).

Run one step at a time and inspect its results before continuing. In the commands below, `raw` is your waveform folder, `stations.txt` your station table, and `output` the results folder. Use a new output directory for a new project.

Processing steps write `figures/` (diagnostics), `data/` (results), `log.txt` (progress and warnings), and `params.yaml` (settings, derived values and completion status). GMT/PyGMT is needed for maps and sections. If a map is absent, consult the log and the corresponding CSV table.

## Main line

| Step | Command | The question to answer before going on |
|---|---|---|
| [0. Prepare inputs and configuration](tutorial/0_prepare.md) | `swant init` | Do the dates, stations, band and disk use suit the deployment? |
| [1. Clean the recordings](tutorial/1_clean.md) | `swant clean` | Are all stations there, at the right place and time? |
| [2. Cross-correlate and stack](tutorial/2_correlate.md) | `swant cc` | In which band and up to which distance are surface waves visible? |
| [3. Measure dispersion](tutorial/3_dispersion.md) | `swant disp` | Does the reference follow the fundamental mode, and are the curves coherent? |
| [4. Invert the travel times](tutorial/4_inversion.md) | `swant inv` | Does the model fit the data, and has the inversion converged? |
| [5. Test the resolution and interpret the model](tutorial/5_resolution.md) | `swant checker`, `swant resolution` | Which structures, at which depths, can be trusted? |
| [6. Reruns, exports and troubleshooting](tutorial/6_reruns.md) | | From which step on must be rerun after a change? |

## Optional topics
Pages on single methods, such as Love waves, the smoothing weight or noise from one side, are in [How to use each method](howto.md). When a command stops with a message you do not understand, look in [Troubleshooting](troubleshooting.md).

```{toctree}
:hidden:

tutorial/0_prepare
tutorial/1_clean
tutorial/2_correlate
tutorial/3_dispersion
tutorial/4_inversion
tutorial/5_resolution
tutorial/6_reruns
```
