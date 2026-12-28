# Azimuths of horizontal channels

[中文](azimuths.zh.md) | English

Love waves need the azimuths of the horizontal channels. `swant orient` compares the horizontal records of neighbouring stations and reports instruments that are turned, exchanged or dead. It comes after `swant clean` and changes nothing.

![Directions of the north channels of all stations on a circle](../figures/gallery/azimuths.svg)

*One point for each of the 36 stations, in the direction its north channel really points relative to the azimuth given. The horizontal records of `SY.Q015` were rotated 35° clockwise to illustrate the check; it is marked red with its name (`turn_deg = 34.8° ± 0.7°`, `turned`), while the other 35 stations cluster near the top.*

## Commands

```bash
swant orient -c my_love.yaml           # after swant clean; one day of records is enough
```

The table is `output/5_orientation/data/orientation.csv`. `turn_deg` is the angle to add to the azimuth given, and `check` names the stations to look at:

| `check` | Meaning |
|---|---|
| `turned` | off by more than 10° and more than twice its error; the neighbours are not |
| `turned like its neighbours` | a group of stations is off |
| `reversed` | the channels are exchanged, or one has the wrong sign |
| `one channel weak or dead` | leave the station out |
| `too few stations near` | no answer |

Compare with the field notes. Without notes, correct the stations that are `turned` by `turn_deg`, the best estimate there is. A group that is `turned like its neighbours` may be an effect of a nearby source or of the ground: correct it only when other days give the same angle.

This writes the table of azimuths from which [Files](../files.md#azimuths-without-responses) makes the StationXML file, for channels taken to point north so far:

```python
import csv

with open("azimuths.csv", "w") as out:
    out.write("network,station,longitude,latitude,azimuth\n")
    for r in csv.DictReader(open("output/5_orientation/data/orientation.csv")):
        turn = float(r["turn_deg"]) if r["check"] == "turned" else 0.0
        out.write("%s,%s,%s,%.1f\n" % (r["station"].replace(".", ",", 1), r["lon"], r["lat"], turn))
```

Name the StationXML file in `data.response`, leave out the stations it does not hold (`data.exclude_stations`), and run `swant clean` again.

## Notes

- A turn of the whole array, such as a forgotten magnetic declination, does not show. It takes one station of known azimuth, or P waves of earthquakes.
- The waves must be longer than 2.6 times the distance to several neighbours. If the errors are large, lower `cc.fmin_hz` and run `swant clean` again.
- A strong source inside the array turns the motion around itself. Use other days then.

[Love waves](love.md) · [Manual](../manual/5_dispersion.md)
