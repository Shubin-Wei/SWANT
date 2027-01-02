# Preparing data

[中文](prepare.zh.md) | English

SWANT needs continuous records and a table of the stations. `swant init` reads both and writes a configuration file with suggested settings.

## Where the records come from

**Your own records.** Put the files into one folder, in any arrangement, and write a [station table](#station-table).

**Records of a public data centre.** `swant download` fetches records, responses and the station table together:

```bash
swant download -o data --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ \
    --start 2008-10-01 --end 2008-12-31
```

The downloaded folder holds all that `swant init` needs. The tutorial [Regional network](tutorials/regional.md#download) starts from such data.

**Correlations or dispersion curves of another program.** They can take the place of the first steps, see [Data](features/data.md).

## Records

- **Component.** The vertical component for Rayleigh waves, two horizontal components for Love waves.
- **Format.** Any format ObsPy reads, such as miniSEED and SAC.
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

Add the options that fit your data:

- `--velocity SLOW FAST`: the slowest and the fastest phase velocity expected, in km/s. Give it for a dense array; without it SWANT takes 0.15–3.2, or 2.5–4.5 when the longest pair exceeds 100 km.
- `--array line`: the stations form a line.
- `--wave love`: for Love waves.
- `--channel "*Z"`: the records hold several channels.
- `--response FILE`: the instruments differ.

`swant init` prints the dates, the number of stations on each day, the suggested settings with their reasons, and the disk space needed.

## Settings to check

Before the first run, open `my.yaml` and check these settings. The others can keep their values.

- **Dates** (`data.start_date`, `data.end_date`): most stations recorded in this period. Both days are included.
- **Velocities** (`data.velocity_range_kms`): the surface waves of the area lie within the range. A narrower range makes the later steps faster.
- **Sampling rate** (`clean.fs_hz`): every sampling rate of the records is a whole multiple of it.
- **Band** (`cc.fmin_hz`, `cc.fmax_hz`): it holds the periods of interest and ends at or below 0.4 × `clean.fs_hz`.
- **Sub-stacks** (`cc.substack_hours`): each pair has at least three; the screen shows the estimate.

:::{tip}
**Dense arrays.** The suggested sampling rate follows from the distance between neighbouring stations and can be higher than the target needs; the disk space and the time grow with it. A wave senses the ground to about a third of its wavelength, so frequencies above v/(3 z) add nothing, with z the shallowest depth of interest and v the velocity there. For 0.05 km and 0.7 km/s this is about 5 Hz: `cc.fmax_hz: 10` and `clean.fs_hz: 25` are enough.
:::

[Parameters](parameters.md) shows the whole file, and [How `swant init` chooses its suggestions](init_rules.md) gives the rules. Next, run the steps as in the [tutorials](tutorials/regional.md#cleaning).

```{toctree}
:hidden:

init_rules
```
