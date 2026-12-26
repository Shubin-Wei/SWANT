# Prepare the input

[中文](0_prepare.zh.md) | English

`swant init` reads your records and station table and writes a configuration file with suggested values.

## Records and stations

The records are continuous recordings of the vertical component (for [Love waves](love.md), of two horizontal components) in a format that ObsPy reads, in any folder layout. The station table has a header and is separated by commas or spaces; StationXML works too:

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

Coordinates are in degrees, elevations in metres. The codes must be those in the headers of the records. `network` can be left out when the station codes are unique, and `elevation` is optional. For instruments that were moved, see [Input files](../files.md#station-table).

## Write the configuration

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

| Option | Use it when |
|---|---|
| `--wave love` | you measure Love waves; the default is Rayleigh waves |
| `--array line` | the stations form a line |
| `--velocity SLOW FAST` | you know the range of phase velocities at your site (km/s) |
| `--channel "*Z"` | the records hold several channels |
| `--response FILE` | the instruments differ and their responses have to be removed |

Without `--velocity` the range is 0.15–3.2 km/s, or 2.5–4.5 km/s when the longest pair exceeds 100 km. A narrower range makes the correlations shorter and the later steps faster.

`swant init` prints the dates, the number of stations on each day, the suggested settings and the disk space they need.

## Check the settings

Open `my.yaml` and look at these before the first run; keep the others for now.

| Setting | What to check |
|---|---|
| `data.start_date`, `data.end_date` | a period in which most stations recorded; both days are included |
| `data.velocity_range_kms` | contains the surface waves of your site |
| `clean.fs_hz` | the sampling rate after decimation, a whole fraction of every raw rate |
| `cc.fmin_hz`, `cc.fmax_hz` | the band you want; at most 0.4 × `clean.fs_hz` |
| `cc.substack_hours` | gives at least three sub-stacks for each pair; the terminal shows the estimate |
| `plots.relief` | `null` for maps without terrain |

Paths in the file are relative to the folder of the file. [`example.yaml`](../../examples/example.yaml) is a complete configuration, [Parameters](../parameters.md) describes every setting, and [How `swant init` chooses its suggestions](../init_rules.md) explains the suggested values.

Next: [clean the records](1_clean.md).
