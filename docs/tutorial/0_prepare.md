# 0. Prepare inputs and configuration

[中文](0_prepare.zh.md) | English

You need continuous records and a station table; `swant init` reads both and writes a configuration file with suggested values, which you then check.

## Records and station table

Prepare continuous seismic recordings (e.g. miniSEED or SAC) of the vertical component, or of two horizontal components for [Love waves](../howto/love_waves.md), and a station table with a header (CSV or whitespace separated), or StationXML. Example station table:

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

Longitude and latitude are in degrees, and elevation is in metres (optional). Network and station codes must match the waveform headers. The network column may be omitted when the station code is unique. See [Input and output files](../files.md#station-table) for the table format when instruments have been moved.

## Write the configuration

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

Replace the three input/output paths with your own. Use the default layout for an areal array, or add `--array line` for a linear array. Without prior Rayleigh-wave phase-velocity information, init uses 0.15–3.2 km/s (2.5–4.5 km/s when the longest pair exceeds 100 km) (stiff soil to crystalline upper crust). If local velocity information is available, give the range with `--velocity SLOW FAST` (km/s). For particularly soft sediments or velocities outside the default range, adjust it using local information. A wide velocity range increases correlation lag, segment length and storage. Refine the range after the first pass using the arrivals and dispersion results in sections 2 and 3.

Init reads record headers, with `headers read` progress, elapsed time and estimated time remaining in the terminal. It reports the selected UTC dates, daily station counts, suggested settings and storage estimates, and writes `my.yaml`. Coverage estimates are based on headers. Check unmatched-station warnings before reading daily counts, whose denominator is the number of matched stations in the selected deployment. Check the actual valid recording times after cleaning.

## Check it before the first run

Open `my.yaml` and review the following before the first run.

- **REQUIRED** Check `output_dir`, `data.raw_dir` and `data.station_file`. Relative paths in the configuration are resolved from the YAML file's directory.
- **REVIEW (records)** Check `data.channel` (default `*Z`), `data.array`, the velocity range and the dates. Supply response files or a directory in `data.response` for mixed instruments. Both dates are inclusive. Use the daily station counts from init to select a continuous interval with good coverage for an initial run.
- **REVIEW (sampling and band)** Check `clean.fs_hz`, `cc.fmin_hz` and `cc.fmax_hz` against the storage estimate and your target. The suggested high-frequency edge is the sampling limit. When reducing the sampling rate, every raw rate must be an integer multiple of it, and `cc.fmax_hz` must be at most 0.4 times it. Keep the suggested lag and segment length initially.
- **REVIEW (time coverage)** Check the terminal's `sub-stack hours` estimates. A sub-stack groups correlations in time for estimating their repeatability (jackknife error). Default quality control requires at least three usable sub-stacks per pair. If you shorten the date range, choose a shorter `cc.substack_hours` (a divisor of 24) to retain sufficient groups for the pairs of interest. Check the updated estimates at the start of cleaning.
- **ADVANCED** Keep the defaults initially. `cores: auto` uses 80 % of the idle cores; set a number to limit it. Set `plots.relief: null` for maps without online relief.

Init requires a new configuration filename. Edit the YAML directly to change an existing configuration. See [example.yaml](../../examples/example.yaml) for a complete example and [How `swant init` chooses its suggestions](../init_rules.md) for the basis of the velocity range and the rules for sampling and band suggestions. When ready, run `swant clean -c my.yaml` ([step 1](1_clean.md)).
