# Commands

[中文](commands.zh.md) | English

Each step of SWANT is one command: `swant COMMAND -c CONFIG`. `swant COMMAND --help` lists all options.

## Main steps

| Command | What it does | Result folder |
|---|---|---|
| `swant download` | fetch records, responses and a station table from open data centres ([how](tutorial/download.md)) | chosen with `-o` |
| `swant init` | write the configuration, with values suggested from the records ([how](prepare.md)) | – |
| `swant clean` | match the stations, clean and decimate the daily records ([how](tutorial/clean.md)) | `1_clean` |
| `swant cc` | correlate and stack the station pairs ([how](tutorial/correlate.md)) | `2_cc` |
| `swant disp` | measure the phase and group velocities ([how](tutorial/dispersion.md)) | `3_disp` |
| `swant maps` | velocity maps of single periods ([how](gallery/velocity_maps.md)) | `5_maps` |
| `swant inv` | invert the travel times for a 3-D Vs model ([how](tutorial/inversion.md)) | `4_inv` |
| `swant joint` | invert Rayleigh and Love waves together ([how](gallery/radial_anisotropy.md)) | `5_joint` |

## Tests of the model

| Command | What it does | Result folder |
|---|---|---|
| `swant checker` | checkerboard test ([how](gallery/checkerboard.md)) | `5_checker_<size>km` |
| `swant resolution` | averaging kernels ([how](gallery/averaging_kernels.md)) | `5_resolution` |
| `swant lcurve` | compare smoothing weights ([how](gallery/smoothing_weight.md)) | `5_lcurve` |
| `swant starts` | invert from other starting models ([how](gallery/starting_models.md)) | `5_starts` |

## Others

| Command | What it does | Result folder |
|---|---|---|
| `swant orient` | compare the azimuths of horizontal channels ([how](gallery/azimuths.md)) | `5_orientation` |
| `swant clock` | check station clock errors ([how](gallery/clocks.md)) | `5_clock` |
| `swant sources` | look for noise sources near the array ([how](gallery/noise_sources.md)) | `5_sources` |
| `swant figures` | draw the figures of finished steps again ([how](#export-and-redraw)) | – |
| `swant export-sac` | write the stacked correlations as SAC files | chosen with `-o` |
| `swant check` | test the installation ([how](installation.md)) | – |

## Options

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

Gaps are kept, and so are stations less than 1 km apart, which ObsPy drops by default. The response files hold every epoch of the channel.

### `swant lcurve`

`swant lcurve` defaults to scanning seven weights: 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2. A custom `--weights` list must have at least three distinct positive weights. A sweep takes roughly the number of weights × an inversion and requires a completed inversion with matching settings. Compare `5_lcurve/figures/lcurve.png` and `5_lcurve/data/lcurve.csv`; revise the range if no corner is found. See the [manual](manual/6_inversion.md).

### `swant starts`

`swant starts` repeats the inversion of `4_inv` from three other starting models: faster and slower by `--change` percent (default 10) and a straight line between the surface and the half-space. Everything else stays as in `4_inv`, so it takes about three inversions. No common value was found in the literature; 10 is a choice of SWANT. See [the guide](gallery/starting_models.md).

### `swant resolution`

`swant resolution` reads the finished `4_inv`. Options: `--nodes N` (default 500: the most nodes evaluated) and `--errors` (also the standard deviation of Vs and its parts, [manual](manual/7_resolution.md)). Every depth is kept and the nodes under the array are thinned evenly in the horizontal; more nodes hardly change the medians per depth or the time. It needs `inv.damping` > 0 and holds a matrix of (number of travel times)² × 8 bytes, 3.8 GB for 21 800. The two examples took 40 s (11 000 travel times) and 7 min (21 800, 81 000 nodes) on 10 cores. See the [manual](manual/7_resolution.md).

### `swant checker`

Options of the command: `--size KM` (required: a checkerboard only speaks for its own cell size, so test several; at least twice the grid spacing of `swant inv`), `--flip-depth KM [KM ...]` (the sign of the pattern reverses below each of these depths; without it an areal array keeps one sign, and for a line the depths follow from the depth nodes), `--waves` (phase travel times of waves through the checkerboard, whatever `inv.travel_times`; for cells narrower than about two wavelengths; results in `5_checker_<size>km_waves`) and `--joint` (test `swant joint` with patterns in Vsv and Vsh/Vsv, in one and in the other; run it with the Rayleigh waves' configuration after `swant inv` of both waves; results in `5_checker_joint_<size>km`). See the [manual](manual/7_resolution.md).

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
swant figures -c my.yaml                # redraw the figures of all steps
swant figures -c my.yaml --steps inv    # only those of swant inv
```

`plots.*` sets the depths of the slices, the colour range, the relief and the resolution of the figures. Models and measurements are plain tables and HDF5 files, described in [Files](files.md), and can be read with the [Python functions](api.md).

### Existing dispersion

Set `dispersion.file` and `data.station_file` in a configuration. Run `swant disp -c my.yaml` then `swant inv -c my.yaml`. Set `dispersion.merge: true` to also measure from the correlations; run the usual upstream steps first. See [Existing dispersion](gallery/existing_dispersion.md).
