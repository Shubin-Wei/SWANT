# Commands

[中文](commands.zh.md) | English

Each step of SWANT is one command: `swant COMMAND -c CONFIG`. `swant COMMAND --help` lists all options.

## Main steps

| Command | What it does | Result folder |
|---|---|---|
| `swant download` | fetch records, responses and a station table from open data centres ([how](tutorials/regional.md#download)) | chosen with `-o` |
| `swant example` | make the noise records of an invented array over a known model ([how](tutorials/dense.md)) | chosen with `-o` |
| `swant init` | write the configuration, with values suggested from the records ([how](prepare.md)) | – |
| `swant clean` | match the stations, clean and decimate the daily records ([how](tutorials/regional.md#cleaning)) | `1_clean` |
| `swant cc` | correlate and stack the station pairs ([how](tutorials/regional.md#cross-correlation)) | `2_cc` |
| `swant disp` | measure the phase and group velocities ([how](tutorials/regional.md#dispersion)) | `3_disp` |
| `swant maps` | velocity maps of single periods ([how](features/dispersion.md#phase--and-group-velocity-maps)) | `5_maps` |
| `swant inv` | invert the travel times for a 3-D Vs model ([how](tutorials/regional.md#inversion)) | `4_inv` |
| `swant twostep` | Vs from the velocity maps, node by node ([how](features/inversion.md#two-step-inversion)) | `5_twostep` |
| `swant joint` | invert Rayleigh and Love waves together: radial anisotropy ([how](features/inversion.md#radial-anisotropy)) | `5_joint` |
| `swant azimuthal` | Vsv and azimuthal anisotropy of a regional network ([how](features/inversion.md#azimuthal-anisotropy)) | `5_azimuthal` |

## Tests of the model

| Command | What it does | Result folder |
|---|---|---|
| `swant checker` | checkerboard test ([how](features/tests.md#checkerboard)), or test of one anomaly ([how](features/tests.md#one-anomaly)) | `5_checker_<size>km`, `5_checker_only_…`, `5_checker_without_…` |
| `swant resolution` | averaging kernels ([how](features/tests.md#averaging-kernels-and-errors)) | `5_resolution` |
| `swant lcurve` | compare smoothing weights ([how](features/tests.md#smoothing-weight)) | `5_lcurve` |
| `swant starts` | invert from other starting models ([how](features/tests.md#starting-models)) | `5_starts` |

## Others

| Command | What it does | Result folder |
|---|---|---|
| `swant orient` | compare the azimuths of horizontal channels ([how](features/data.md#orientation-of-horizontal-channels)) | `5_orientation` |
| `swant clock` | check station clock errors ([how](features/data.md#clock-errors)) | `5_clock` |
| `swant sources` | look for noise sources near the array ([how](features/correlation.md#noise-sources-near-the-array)) | `5_sources` |
| `swant figures` | draw the figures of finished steps again ([how](#export-and-redraw)) | – |
| `swant export-sac` | write the stacked correlations as SAC files | chosen with `-o` |
| `swant check` | test the installation ([how](installation.md)) | – |

## Options

The commands that compute take `--cores NUMBER`, the most cores to use. Without it, `cores` of the configuration applies; where that is `auto`, 80 % of the idle cores are used.

### `swant example`

`swant example NAME -o FOLDER` computes synthetic noise records, their station table and the true model, `true_model.csv`.

- `quick`: 36 stations 2 km apart, one day; for the [first example](installation.md#a-first-example).
- `dense`: 100 stations 1.5 km apart, two days; for the tutorial [Dense array](tutorials/dense.md).
- `line`: 81 stations 0.2 km apart along a line, two days; for the tutorial [Line of stations](tutorials/line.md).

### `swant init`

Required are `-o` (the configuration to write), `--raw` (the folder of the records), `--stations` (the station table) and `--out` (the folder of the results). With correlations of another program, `--correlations` replaces `--raw`. The other options are described in [Preparing data](prepare.md#configuration-file).

### `swant maps`

`--weight VALUE`: the smoothing weight; `inv.weight` by default.

### `swant download`

Optional; given on the command line, not in the configuration.

| Option | Default | Meaning and basis |
|---|---|---|
| `-o` | required | folder for the waveforms, responses and station table |
| `--start`, `--end` | required | first and last UTC day, both included |
| `--network`, `--station` | all | codes, comma-separated, wildcards `*` and `?`. A long station list is sent in several requests |
| `--region` | none | WEST EAST SOUTH NORTH (degrees). `--network` or `--region` must be given |
| `--channel` | HHZ, BHZ, MHZ, EHZ, LHZ, HLZ, BLZ, MLZ, ELZ, LLZ, SHZ, DPZ, GPZ, CPZ, EPZ, SPZ | vertical channels in order of preference; each station gives the first one it has. The seismometer codes follow the order of ObsPy's mass downloader; the geophone codes of nodal arrays (`DPZ` and others) are added |
| `--wave` | rayleigh | `love`: both horizontal channels of one instrument instead of the vertical one; `--channel` then takes patterns such as `HH[NE12]` (default: the instruments above, in the same order) |
| `--provider` | EarthScope | data centres by [ObsPy name](https://docs.obspy.org/packages/obspy.clients.fdsn.html) or address, the preferred one first |
| `--list` | off | only list the stations and the estimated size (stations recording all the time, compressed records of 2 bytes per sample; uncompressed ones, 4 or 8 bytes per sample, take 2–4 times as much, and the station services do not say which a centre holds) |

When a data centre limits the requests (HTTP 429) or is out of service (HTTP 503), SWANT sends it no more, goes on with the other centres, writes the station table of what it has, and ends with a message. Run the same command again later to fetch the rest.

Gaps are kept, and so are stations less than 1 km apart, which ObsPy drops by default. The response files hold every epoch of the channel.

### `swant lcurve`

Inverts with several smoothing weights and compares the residuals with the roughness of the models ([method](manual/6_inversion.md)). Run `swant inv` first. The time is about that of one inversion times the number of weights.

`--weights`: the weights to compare, at least three; 0.02, 0.05, 0.1, 0.2, 0.5, 1 and 2 by default. If the curve has no corner, try a wider range.

### `swant starts`

Repeats `swant inv` from three other starting models: faster, slower, and increasing linearly with depth ([how to use it](features/tests.md#starting-models)). It takes about three inversions.

`--change`: how much faster and slower, in percent, 10 by default. The literature has no common value; this one is a convention.

### `swant resolution`

Computes the averaging kernels of the model of `swant inv` ([method](manual/7_resolution.md)).

- `--errors`: also the standard deviation of Vs and its parts.
- `--nodes NUMBER`: the most nodes to compute, 500 by default. Where there are more, every depth is kept and the nodes are thinned evenly in the horizontal.

The memory grows with the square of the number of travel times: 22 000 need about 4 GB, and 7 minutes on 10 cores.

### `swant checker`

Give one of the first four options.

- `--size KM`: a checkerboard of this cell size, at least twice the grid spacing of `swant inv`. A checkerboard only speaks for its own cell size, so test several.
- `--only WEST EAST SOUTH NORTH TOP BOTTOM`: the true model is the starting model with the anomaly of `swant inv` in this box (degrees, km). It shows how much of the anomaly comes back.
- `--without WEST EAST SOUTH NORTH TOP BOTTOM`: the true model is that of `swant inv` with the starting model in this box. It shows whether an anomaly appears where there is none.
- `--recover`: the true model is the whole model of `swant inv`.
- `--flip-depth KM [KM ...]`, with `--size`: the sign of the pattern reverses below each of these depths. Without it an areal array keeps one sign, and for a line the depths follow from the depth nodes.
- `--waves`: phase travel times of waves through the true model, whatever `inv.travel_times`, for cells narrower than about two wavelengths. `_waves` is added to the name of the folder.
- `--joint`, with `--size`: test `swant joint` with patterns in Vsv and Vsh/Vsv, in one and in the other. Run it with the configuration of the Rayleigh waves after `swant inv` of both waves. Results in `5_checker_joint_<size>km`.

See the [method](manual/7_resolution.md).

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

Results of an earlier version can still be used. The [release notes](changelog.md) say when a step should be repeated.

## Export and redraw

```bash
swant export-sac -c my.yaml -o sac      # stacked correlations as SAC files
swant export-sac -c my.yaml -o daily --daily --stations NET.A NET.B   # each sub-stack of these stations
swant figures -c my.yaml                # redraw the figures of all steps
swant figures -c my.yaml --steps inv    # only those of swant inv
```

With `--daily` every pair has a folder with one file per sub-stack, named by its start in UTC (`YYYY-MM-DDTHHMMSS.sac`). The start is the reference time of the file, `b` the first lag and `user0` the number of segments. Programs that measure changes of velocity with time, such as [SeisMIC](https://petermakus.github.io/SeisMIC/), can read them.

`plots.*` sets the depths of the slices, the colour range, the relief and the resolution of the figures. Models and measurements are plain tables, NetCDF and HDF5 files, described in [Files](files.md), and can be read with the [Python functions](api.md).

## Existing dispersion

Set `dispersion.file` and `data.station_file` in a configuration. Run `swant disp -c my.yaml` then `swant inv -c my.yaml`. Set `dispersion.merge: true` to also measure from the correlations; run the usual upstream steps first. See [Existing dispersion](features/data.md#existing-dispersion).
