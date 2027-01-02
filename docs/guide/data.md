# 1. Preparing data

[中文](data.zh.md) | English

SWANT needs continuous records and a table of the stations. `swant init` reads both and writes the configuration file for all later steps. SWANT can also start from existing [correlations](#existing-correlations) or [dispersion curves](#existing-dispersion).

The eight pages of this guide follow one data set through all steps: open records of the USArray Transportable Array around Yellowstone (network TA, [doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)), 92 stations about 60 km apart, three months, one sample per second. Each page shows the command and its figures first, then the settings for other data. The data set needs about 10 GB of disk space. On 14 cores the steps up to the model take about 15 minutes, the download excluded.

## Records

- **Component.** The vertical component for Rayleigh waves, two horizontal components for Love waves.
- **Format.** Any format ObsPy reads, such as miniSEED and SAC. Put the files into one folder, in any arrangement.
- **Time.** The stations must have recorded at the same time. A dense array a few kilometres wide needs days to weeks, a regional network months.
- **Instruments.** When the instruments differ, their responses are needed too (StationXML, RESP or dataless SEED).

## Download

`swant download` fetches open records from FDSN data centres, together with the instrument responses and a station table. These are the records of the guide:

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ
```

The folder `ta` then holds the records (1 GB) and all that `swant init` needs. `--list` shows the stations and the size without downloading, `--wave love` fetches the two horizontal channels, and `--provider` chooses the data centres. All options are in [Commands](../commands.md#swant-download).

:::{note}
If the download stops, repeat the command: it asks only for what is missing. When a data centre limits the number of requests or is out of service, SWANT continues with the others and ends with a message. Repeat the command later for the rest.
:::

## Station table

A text file with a header, separated by commas or spaces, or a StationXML file:

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

Coordinates are in degrees, elevations in metres. The codes must be those in the headers of the records. `network` can be left out when no station code occurs twice, and `elevation` is optional. For stations that were moved, see [Station table](../files.md#station-table).

## Configuration file

`swant init` writes a configuration file with a suggested value for every setting. It prints the dates, the number of stations on each day, the suggestions with their reasons, and the disk space needed.

```bash
swant init -o yellowstone.yaml --raw ta/waveforms --stations ta/stations.csv \
    --response ta/responses --out output
```

Change these settings in `yellowstone.yaml`; the following pages explain them:

```yaml
disp:
  fmin_hz: 0.02       # 50 s
  fmax_hz: 0.15       # 6.7 s
inv:
  weight: 0.5
plots:
  section_lines: [[-114.7, 42.56, -108.27, 45.56], [-112.55, 46.47, -108.85, 42.39]]
```

`plots.section_lines` gives the two ends (longitude, latitude) of each vertical section. Here one follows the Snake River Plain and the other crosses it; both pass through Yellowstone.

![Stations on a relief map](../figures/regional/stations.svg)

*The 92 stations. The longest pair is 930 km apart.*

With other data, add the options that fit:

- `--velocity SLOW FAST`: the slowest and the fastest phase velocity expected, in km/s. Give it for a dense array; without it SWANT takes 0.15–3.2, or 2.5–4.5 when the longest pair exceeds 100 km.
- `--array line`: the stations form a line.
- `--wave love`: for Love waves.
- `--channel "*Z"`: the records hold several channels.
- `--response FILE`: the instruments differ.

## Settings to check

Before the first run, open the configuration and check these settings. The others can keep their values.

- **Dates** (`data.start_date`, `data.end_date`): most stations recorded in this period. Both days are included.
- **Velocities** (`data.velocity_range_kms`): the surface waves of the area lie within the range. A narrower range makes the later steps faster.
- **Sampling rate** (`clean.fs_hz`): every sampling rate of the records is a whole multiple of it.
- **Band** (`cc.fmin_hz`, `cc.fmax_hz`): it holds the periods of interest and ends at or below 0.4 × `clean.fs_hz`.
- **Sub-stacks** (`cc.substack_hours`): each pair has at least three; the screen shows the estimate.

:::{tip}
**Dense arrays.** The suggested sampling rate follows from the distance between neighbouring stations and can be higher than the target needs; the disk space and the time grow with it. A wave senses the ground to about a third of its wavelength, so frequencies above v/(3 z) add nothing, with z the shallowest depth of interest and v the velocity there. For 0.05 km and 0.7 km/s this is about 5 Hz: `cc.fmax_hz: 10` and `clean.fs_hz: 25` are enough.
:::

[Parameters](../parameters.md) shows the whole file, and [How `swant init` chooses its suggestions](../init_rules.md) gives the rules. The next step is [cleaning](cleaning.md).

## Existing correlations

Use this when a data set contains correlations instead of records. `swant cc` reads them from SAC files, one per pair of stations, and `swant clean` is not needed.

```bash
swant init -o my.yaml --correlations sac --stations stations.txt --out output
swant cc   -c my.yaml
swant disp -c my.yaml
swant inv  -c my.yaml
```

State in `my.yaml` what the files contain, as given in the description of the data set:

```yaml
correlations:
  convention: minus_dC/dt       # C, minus_C, dC/dt or minus_dC/dt
```

`C` is the cross-correlation and `minus_dC/dt` the empirical Green's function. For Love waves add `--wave love`, give the transverse correlations with `--correlations` and the radial ones in `correlations.folder_rr`. The header fields required are listed in [Input files](../files.md#correlations-computed-elsewhere).

:::{warning}
A wrong convention shifts all travel times by a quarter or half a period, and the dispersion curves still look smooth. `swant cc` checks the convention against the data and prints a `WARNING` if they disagree.
:::

## Existing dispersion

Use this when phase or group velocities between stations have been measured already, for example with earthquakes at long periods.

```yaml
dispersion:
  file: curves.csv              # columns sta1, sta2, period_s and c_kms (phase) or u_kms (group)
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`file` can also be a `surfdata.dat` of DSurfTomo with its `DSurfTomo.in` beside it. Set `inv.data: group` if the file holds group velocities only. With `dispersion.merge: true` the values are combined with those that SWANT measures from the noise; where both exist for a pair and period, their mean is used and `log.txt` gives their difference.

:::{note}
The file must contain the fundamental mode with correct cycle counts. SWANT cannot test this without the waveforms.
:::
