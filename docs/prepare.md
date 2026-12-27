# Preparing data

[中文](prepare.zh.md) | English

SWANT needs continuous records and a table of the stations. `swant init` reads both and writes a configuration file with suggested settings.

Records downloaded with [`swant download`](tutorial/download.md) are ready to use. Correlations computed elsewhere are described in [Existing correlations](gallery/existing_correlations.md).

## Records

- **Component.** The vertical component for Rayleigh waves, two horizontal components for [Love waves](gallery/love.md).
- **Format.** Any format ObsPy reads, such as miniSEED and SAC. The folders and file names do not matter.
- **Time.** The stations must have recorded at the same time. A dense array a few kilometres wide needs days to weeks, a regional network months.
- **Instruments.** When the instruments differ, their responses are needed too (StationXML, RESP or dataless SEED).

## Station table

A text file with a header, separated by commas or spaces, or a StationXML file:

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

Coordinates are in degrees, elevations in metres. The codes must be those in the headers of the records. `network` can be left out when no station code occurs twice, and `elevation` is optional. For stations that were moved, see [Station table](files.md#station-table).

## Configuration file

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

| Option | When to use it |
|---|---|
| `--velocity SLOW FAST` | the range of phase velocities is known (km/s). Without it: 0.15–3.2, or 2.5–4.5 when the longest pair exceeds 100 km |
| `--array line` | the stations form a line |
| `--wave love` | for Love waves |
| `--channel "*Z"` | the records hold several channels |
| `--response FILE` | the instruments differ |

`swant init` prints the dates, the number of stations on each day, the suggested settings with their reasons, and the disk space needed.

## Settings to check

Before the first run, open `my.yaml` and check these settings. The others can keep their values.

| Setting | Check that |
|---|---|
| `data.start_date`, `data.end_date` | most stations recorded in this period; both days are included |
| `data.velocity_range_kms` | the surface waves of the area lie within it; a narrower range makes the later steps faster |
| `clean.fs_hz` | every sampling rate of the records is a whole multiple of it, and it is no higher than the target needs, see below |
| `cc.fmin_hz`, `cc.fmax_hz` | the band holds the periods of interest and ends below 0.4 × `clean.fs_hz` |
| `cc.substack_hours` | each pair has at least three sub-stacks; the screen shows the estimate |
| `plots.relief` | it is `null` if the maps should have no relief |

**Dense arrays.** The suggested sampling rate follows from the distance between neighbouring stations and can be far higher than the target needs; the disk space and the time grow with it. A wave senses the ground to about a third of its wavelength, so frequencies far above v/(3 z) add nothing, with z the shallowest depth of interest and v the velocity there. For 0.05 km and 0.7 km/s this is about 5 Hz: `cc.fmax_hz: 10` and `clean.fs_hz: 25` are enough. A [worked example](init_rules.md#worked-example) goes through the numbers.

[`example.yaml`](../examples/example.yaml) is a complete file. [Parameters](parameters.md) describes every setting, and [How `swant init` chooses its suggestions](init_rules.md) gives the rules.

Next: run the steps as in the [tutorial](tutorial/clean.md).

```{toctree}
:hidden:

init_rules
```
