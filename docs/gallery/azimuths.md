# Azimuths of horizontal channels

[中文](azimuths.zh.md) | English

Love waves need the azimuths of the horizontal channels. `swant orient` compares the horizontal records of neighbouring stations and reports instruments that are turned, exchanged or dead. It comes after `swant clean` and changes nothing.

![Directions of the north channels of all stations on a circle](../figures/gallery/azimuths.svg)

*One point for each of the 36 stations, in the direction its north channel really points relative to the azimuth given. All lie at the top: no station is turned. A turned station would be red, with its name.*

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

Compare with the field notes, put the corrected azimuths into a [StationXML file](../files.md#azimuths-without-responses) and run `swant clean` again.

## Notes

- A turn of the whole array, such as a forgotten magnetic declination, does not show. It takes one station of known azimuth, or P waves of earthquakes.
- The waves must be longer than 2.6 times the distance to several neighbours. If the errors are large, lower `cc.fmin_hz` and run `swant clean` again.
- A strong source inside the array turns the motion around itself. Use other days then.

[Love waves](love.md) · [Manual](../manual/5_dispersion.md)
