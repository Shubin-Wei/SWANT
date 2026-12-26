# Tutorial

[中文](tutorial.zh.md) | English

The tutorial follows one data set through all steps: what each command does, which figures to look at, and which settings to change when they do not look right. The figures are those SWANT draws for the data of the [quick start](quickstart.md), so you can make them yourself; with your own records they look alike.

| Step | Command | Result |
|---|---|---|
| [Prepare the input](tutorial/0_prepare.md) | `swant init` | a configuration file |
| [Clean the records](tutorial/1_clean.md) | `swant clean` | daily records on one time grid |
| [Correlate and stack](tutorial/2_correlate.md) | `swant cc` | one correlation for each pair of stations |
| [Measure dispersion](tutorial/3_dispersion.md) | `swant disp` | phase and group velocities of each pair |
| [Invert for Vs](tutorial/4_inversion.md) | `swant inv` | the 3-D model |
| [Test the resolution](tutorial/5_resolution.md) | `swant checker`, `swant resolution` | the size of the structures the model can show |
| [Rerun, redraw and export](tutorial/6_reruns.md) | `swant figures`, `swant export-sac` | |

Every step writes a folder with `figures/`, `data/`, `log.txt` and `params.yaml` (the settings used). Look at the figures of a step before you start the next one.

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
