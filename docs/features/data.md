# Data

[中文](data.zh.md) | English

## Download of open records

Use `swant download` when the records are in an FDSN data centre. It saves the continuous records, the instrument responses and a station table that `swant init` reads.

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ --list
```

`--list` shows the stations and the estimated size only; leave it out to download. `--wave love` fetches the two horizontal channels, and `--provider` chooses the data centres. All options are in [Commands](../commands.md#swant-download).

:::{note}
Repeat the same command after an interruption; files that are complete are kept. When a data centre limits the number of requests or is out of service, SWANT stops asking this centre, continues with the others and ends with a message. Repeat the command later for the rest.
:::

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

## Orientation of horizontal channels

Use `swant orient` before measuring Love waves. It compares the horizontal records of neighbouring stations and reports instruments that are turned, exchanged or faulty.

```bash
swant orient -c love.yaml       # after swant clean
```

![Directions of the north channels on a map](../figures/anisotropy/orientation.svg)

*Direction in which the north channel of each station points, relative to the majority of the stations. 92 stations, three months.*

`output/5_orientation/data/orientation.csv` lists for each station the deviation (`turn_deg`, clockwise), its error and, in the column `check`, what to look at: `turned`, `turned like its neighbours`, `reversed`, `one channel weak or dead`, or `too few stations near`.

What to do with a deviation:

1. Compare it with the field notes, and with the polarization of P waves if earthquakes were recorded. The P waves take precedence.
2. If the deviation is confirmed, give the correct azimuths in a [StationXML file](../files.md#azimuths-without-responses) and run `swant clean` again.
3. Stations that differ by only 10–15° should be checked but not corrected on this result alone.

:::{note}
The result is relative. A deviation common to all stations, such as a forgotten magnetic declination, does not appear. The comparison of neighbouring stations follows Grigoli et al. (2012, [doi:10.1111/j.1365-246X.2011.05316.x](https://doi.org/10.1111/j.1365-246X.2011.05316.x)); the limit of 10° is a convention of SWANT.
:::

## Clock errors

Use `swant clock` if the clocks of some stations may have been wrong, for example after a failure of GPS. The surface waves at positive and negative lags are shifted in opposite directions by a clock error.

```bash
swant clock -c my.yaml          # after swant cc
```

![Clock offsets of the stations against time](../figures/features/clocks.svg)

*Synthetic records of 36 stations over 30 days, with one constant offset, one drift and one jump. Top: offset of each station and time window. Bottom: the same as curves; coloured: the stations with errors.*

`output/5_clock/data/stations.csv` gives the offset of each station, its range and a remark in `check`: `offset`, `drift/jump`, `uneven noise` or `unmeasurable`. A positive `offset_s` means that the time stamps are early. The command changes no data: correct the records, or leave out the station or the dates.

:::{note}
Offsets are relative to the median of the array. Noise that comes mostly from one side shifts the arrivals too. Then only changes with time are reported, and the constant offset is left empty.
:::

## Days with faulty records

`swant cc` compares the correlations of every station and day with the stack of all other days. `output/2_cc/data/station_days.csv` gives the similarity (1: equal), and `log.txt` names the lowest values. Nothing is excluded automatically.

Look at the records of the days and stations named. Leave them out with `data.exclude_stations` or a shorter period (`data.start_date`, `data.end_date`), and run `swant cc` again.

:::{note}
A low value can also be caused by weak noise on that day. An error that is present on all days, such as a wrong polarity, does not appear.
:::
