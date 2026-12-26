# How the program is organised

[中文](architecture.zh.md) | English

For readers who want to follow the code or change it. How to use the program is in the [tutorials](tutorial/download.md), what each step computes in [Methods](manual/index.md), and the rules for a change in [Contributing](contributing.md).

## From a command to a result

The steps and their order are in the [workflow on the home page](index.md#workflow). Each is a run of its own: it reads the files of the steps before it and writes its own folder. All go the same way through the code:

1. `swant/cli.py` reads the command line, and `swant/config.py` the configuration file.
2. The table `STEPS` in `swant/steps.py` names the function of the step, its folder, the step before it, its options and the settings it depends on. `api.run` calls that function, so a script and the command do the same.
3. The function opens its folder with `with Step(...)` (`swant/step.py`), which keeps the log and `params.yaml`. `need(...)` gives it the files of an earlier step, after checking that they are up to date.
4. When the results are written, `step.draw()` draws the figures from these files.

## The steps

| Command | Reads | Main results | Starts in |
|---|---|---|---|
| `swant init` | records or correlations, station table | configuration file | `init.py` |
| `swant clean` | records, station table, responses | `1_clean`: `days/*.h5` | `clean.py` |
| `swant cc` | `days/*.h5`, or correlation files | `2_cc`: `stack.h5` | `correlate.py`, `read_correlations.py` |
| `swant disp` | `stack.h5`, `2_cc` `days/*.h5` for the errors | `3_disp`: `dispersion.csv`, `measurements.h5` | `disp_run.py` |
| `swant inv` | `dispersion.csv` | `4_inv`: `vs_model.csv`, `dsurftomo/` | `inversion/run.py` |

The optional steps write folders that begin with `5_`; `STEPS` gives the module of each. All files and their columns are in [Input and output files](files.md).

## Folders of the repository

```text
swant/                    the steps up to dispersion, and what all steps share
  steps.py  step.py       the table of the steps; folder, log and checks of one step
  config_template.yaml    every setting with its default
  api.py                  the public Python functions
  resources.py  lock.py   cores, memory and worker processes; two runs on the same results
  inversion/              swant inv and the steps after it, swant maps
    dsurf_*.py            travel times, kernels and iterations after DSurfTomo
  plotting/               one module of figures per step, drawn with GMT; colours in colours.py
tests/                    unit tests, and short runs of the whole chain
examples/                 runs with a known answer; examples/README.md lists them
docs/                     this website, English and Chinese
.github/workflows/        tests on every push, and the website
```

The text at the top of a module says what it computes, from which files and after which papers.

## Reuse and interruption

`params.yaml` holds the settings of the run, a checksum of the input files, the times of the earlier steps, and the status `running`, `finished` or `stopped`. From these `need` decides whether a result can be used; if not, it names the command to repeat. Which settings count for which step is the entry `inputs` in `STEPS`.

`swant clean` and `swant cc` write one file per day and keep those made with the same settings from the same input. The other steps start from the beginning. Daily files get their final name only when they are complete. For the user's side, see [Reruns and exports](commands.md).

## Settings

`config_template.yaml` is the only list of settings and defaults; a key that is not in it is an error. `swant init` fills in the values that depend on the data ([rules](init_rules.md)). What a step derives itself is written into `params.yaml` with its rule. Meaning and basis of each setting are in [Parameters](parameters.md).

To add a setting, put it into the template with a comment, check it in `config.py`, enter it in `inputs` if results depend on it, and describe it in both languages in Parameters.

To add a step, write its function and its figure module, add one entry to `STEPS`, and list its folder in Input and output files. The command, `api.run` and `swant figures` follow from the entry.

## Tests and documents

A test file bears the name of what it tests. `test_pipeline.py` runs the steps one after the other on small inputs; `test_docs.py` and `test_steps.py` compare the documents with the program. The files in `tests/data` were computed with the original programs and are not to be replaced by results of SWANT. After a change of the calculation, also run the [example of the installation page](installation.md#a-two-minute-example) and compare with the numbers given there.

Where each kind of page belongs is in [Contributing](contributing.md#change-the-documents).

## Things to watch

- **Old compiled code.** Numba stores compiled functions beside the modules. After a change in a compiled function that another module calls, the caller may still run the old code. Delete `*.nbi` and `*.nbc` below `swant/`, or set `NUMBA_CACHE_DIR` to a new folder.
- **DSurfTomo numbers.** The `dsurf_*.py` modules follow the original in the order of sums and in single precision; tidying them can change results.
- **Sign of the lag.** Station names of a pair are sorted; positive lag is energy that travels from station 1 to station 2.
- **Worker processes.** Start them with `resources.processes`, which stops them with the step. Limit the BLAS threads in each worker (`limit_threads`), or every one of them takes all cores.
- **Figures.** A figure module draws from result files only; otherwise `swant figures` could not draw the figure again.
