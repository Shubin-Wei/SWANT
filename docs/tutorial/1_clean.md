# Clean the records

[中文](1_clean.zh.md) | English

```bash
swant clean -c my.yaml
```

This step matches the records with the stations, puts them on one time grid for each UTC day, removes offsets and, if asked, the instrument response, and lowers the sampling rate. Gaps stay gaps.

## Check the stations

`figures/stations.png` shows every station of the table. Filled triangles have cleaned data; open circles were not used.

![Map of the stations](../figures/tutorial/stations.png)

- A station in the wrong place: correct its coordinates in the station table.
- A station not used: `log.txt` gives the reason, for instance a code that does not match or records that cannot be read.

## Check the times

| File in `data/` | What to look for |
|---|---|
| `availability.csv` | the hours of valid data of each station and day |
| `record_index.csv` | start and end of every record; a wrong clock shows here |

Shorten the period with `data.start_date` and `data.end_date`, or leave out a faulty station with `data.exclude_stations`.

How the records are processed is described in [Methods 2](../methods/2_cleaning.md). Next: [correlate and stack](2_correlate.md); for Love waves [check the azimuths](../howto/azimuths.md) first.
