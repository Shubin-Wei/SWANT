# 1. Clean the recordings

[中文](1_clean.zh.md) | English

```bash
swant clean -c my.yaml
```

Clean matches records to stations, puts them on a UTC day sampling grid, removes offsets and, if requested, instrument responses, and decimates after low-pass filtering. Gaps are preserved.

The log reports the estimated disk use and number of overlapping pairs with fewer than three sub-stacks for the selected dates. Check these before proceeding. During reading it reports `station-days read`, elapsed and remaining time about once a minute; when the count does not advance it lists the station-days currently being read.

| Inspect in `output/1_clean/` | What to look for and how to respond |
|---|---|
| `figures/stations.png` | Stations should be in their expected locations. Red triangles have cleaned data, open circles were unused. Correct misplaced coordinates and check the log for unused stations. If the map is missing, compare the station table with `data/stations_used.csv`. |
| `data/record_index.csv` | Check `start_utc` and `end_utc` for recorder clock errors. |
| `data/availability.csv`, `log.txt` | Check actual valid recording hours and station coverage against the init estimates. The log gives unused stations, reasons and dates. Investigate missing records, wrong clocks, unreadable files or conflicting sensors. Adjust dates or exclude persistently problematic stations as needed. |

Continue when the stations, timing and coverage are consistent with your deployment. The cleaned daily HDF5 arrays and `stations_used.csv` are the inputs to correlation.

What the step does to the records, and why, is in [methods section 2](../methods/2_cleaning.md).
