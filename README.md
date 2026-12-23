# SWANT

**Surface-Wave Ambient Noise Tomography, from local dense arrays to regional networks: from continuous records to a 3-D shear-velocity model.**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.zh.md) | English

SWANT (*Surface-Wave Ambient Noise Tomography*) is a command-line tool for ambient-noise imaging with areal or linear arrays, from local dense (nodal) arrays to regional networks. It takes continuous vertical-component records and a station table, and gives Rayleigh-wave phase and group velocities between station pairs (Love-wave velocities from two horizontal components, [tutorial](docs/tutorial.md#love-waves-optional)) and a 3-D shear-wave velocity (Vs) model. Each processing step writes its settings, log, results and diagnostic figures to inspect before continuing.

## Steps

![SWANT workflow](docs/figures/workflow.png)

*Workflow for the synthetic areal array. Top: one pair from recordings to dispersion curves (red lines are true curves). Bottom: array dispersion, 3-D model and a 2.5 km checkerboard (1 km depth, part 2). c and U denote phase and group velocity, FTAN is frequency–time analysis, and dVs is the relative Vs perturbation.*

| Command | Purpose | Result directory |
|---|---|---|
| `swant download` (optional) | Fetch continuous records, responses and a station table from open data centres | chosen with `-o` |
| `swant clean` | Match stations, clean daily records and decimate | `1_clean` |
| `swant cc` | Cross-correlate and stack station pairs | `2_cc` |
| `swant disp` | Measure and quality-check dispersion (wave speed versus frequency) | `3_disp` |
| `swant inv` | Invert travel times for a 3-D Vs model | `4_inv` |
| `swant lcurve` (optional) | Inspect the trade-off between fit and smoothing | `5_lcurve` |
| `swant resolution` (optional) | Averaging kernels: over which width and depth range the model is an average | `5_resolution` |
| `swant checker` | Test recovery of structures at different scales | `5_checker_<size>km` |

## Install

Linux, with conda (or mamba) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

`environment.yml` includes `pip -e .`, so creating the environment also installs SWANT in editable mode from the cloned repository. After activating the environment, run `command -v swant` and `swant --version` to check the launcher path and version. Run `python -c 'import swant; print(swant.__file__)'` to check the package location; it should point into the cloned checkout.

GMT through PyGMT (both installed by the environment; with pip, the extra `.[maps]` and a GMT library) draws the maps; without them data processing continues, but maps and sections may be absent.

## Quick start

After activating the environment, work in your own project directory. Prepare:

- Continuous vertical-component recordings in a format ObsPy reads (e.g. miniSEED, SAC), in any folder layout.
- A station table with a header (required `station longitude latitude`; optional `network elevation`), or StationXML. Codes must match the recording headers.

Without your own data, `swant download` fetches both, with the instrument responses, from FDSN data centres (tutorial, [records from open data centres](docs/tutorial.md#records-from-open-data-centres-optional)).

Read [tutorial section 0](docs/tutorial.md#0-prepare-inputs-and-configuration), and initialize with your own paths:

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

For a line add `--array line`. The default phase velocity range is 0.15–3.2 km/s (2.5–4.5 km/s when the longest pair exceeds 100 km); if local velocities are known, add `--velocity SLOW FAST` (km/s). Review the generated my.yaml, then run one step at a time, following the [tutorial](docs/tutorial.md) for result checks.

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

Optionally run `swant lcurve -c my.yaml` to assess the smoothing weight, set `inv.weight`, and rerun inversion. Choose a checkerboard cell size at least twice the horizontal spacing in the inversion log. For example, for spacing no greater than 1 km:

```bash
swant checker -c my.yaml --size 2
```

`swant resolution -c my.yaml` tells, depth by depth, over which width and depth range the final model is an average.

## Results

```text
output/<step>/figures/     diagnostic figures
output/<step>/params.yaml  settings, derived values and their rules
output/<step>/log.txt      progress, warnings and summaries
output/<step>/data/        results:
  1_clean   days/*.h5, stations_used.csv, availability.csv, record_index.csv
  2_cc      stack.h5, days/*.h5
  3_disp    dispersion.csv, measurements.h5, reference.csv, median_vs_reference.csv, fj.h5
  4_inv     vs_model.csv, start_model.csv, start_fit.csv, residuals.csv, dsurftomo/
  5_lcurve  lcurve.csv
  5_resolution  resolution.csv, depth_kernels.csv, centre_kernels.h5
  5_checker_<size>km  model.csv, recovery.csv
```

With a model/file reference, `3_disp/data/reference_input_*` stores a copy of the input. With `--flip-depth`, the checkerboard folder gains a `_flip<depth>km` suffix. Main arrays are HDF5 and tables are CSV; `swant export-sac` exports the stacked correlations. `4_inv/data/dsurftomo/` is a DSurfTomo-format project.

## Examples and documentation

[Two synthetic examples](examples/README.md), an areal array and a line, demonstrate processing raw recordings on a layered model and inversion and checkerboard tests through a model with structures. Comparisons against truth are in [methods, section 9](docs/methods.md#9-accuracy-on-synthetic-data).

![True and recovered model](examples/areal/figures/5_inversion.png)

*Areal example, part 2: true and recovered Vs perturbations and the 2.5 km checkerboard. See the [examples](examples/README.md) for the other processing figures.*

- [Tutorial](docs/tutorial.md): how to run each step and check its results
- [Parameters](docs/parameters.md): settings, defaults and their basis
- [Methods](docs/methods.md): principles, formulas, sources and limits
- [Examples](examples/README.md): synthetic processing, figures and accuracy
- [Releases](https://github.com/Shubin-Wei/SWANT/releases): version changes

## Citation

Please cite the methods you use (listed in [methods](docs/methods.md)), in particular Fang et al. (2015) for the 3-D inversion, and this software ([CITATION.cff](CITATION.cff)).

## License

MIT. The inversion (`swant/inversion/dsurf_*.py`) is a Python port of DSurfTomo (Fang et al. 2015; MIT licence), including its fast-marching travel times from FMST (Rawlinson & Sambridge 2005) and surfdisp96 of Computer Programs in Seismology (Herrmann 2013; MIT licence); their notices are in [LICENSE](LICENSE).
