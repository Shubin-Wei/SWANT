# Check the azimuths of horizontal channels

[中文](azimuths.zh.md) | English

`swant orient` compares the horizontal records of neighbouring stations. It finds instruments whose azimuth disagrees with the others, whose channels are exchanged, or that have a dead channel. It reports them and changes nothing.

**Where it belongs:** after `swant clean`, before `swant cc`; Love waves only.

## When to use it

Before every run with [Love waves](../tutorial/love.md), and so before a [joint inversion](../tutorial/joint.md).

## Run it

After `swant clean`; one day of records is enough:

```bash
swant orient -c my.yaml
```

## Look at the result

`5_orientation/data/orientation.csv` has one row per station. `turn_deg` is the angle to add to the azimuth you gave, and `check` names what needs a look:

| `check` | Meaning |
|---|---|
| `turned` | off by more than 10° and more than twice its error; the neighbours are not |
| `turned like its neighbours` | a group of stations is off: one field party, different ground or a local source of noise |
| `reversed` | the channels are exchanged, or one has the wrong sign |
| `one channel weak or dead` | leave the station out |
| `too few stations near` | no answer |

In panel (c) of the figure the products should follow J₀.

Look at the field notes before you change an azimuth. Put the corrected ones into a [StationXML file](../files.md#azimuths-without-responses) and run `swant clean` again.

In the [Love-wave tutorial](../tutorial/love.md), where all channels are placed correctly, the largest `turn_deg` of 36 stations is 2.6°, half of them are within 0.5°, and no station is marked.

## Notes

- A turn of the whole array, such as a forgotten magnetic declination, cannot be found by comparing stations. Use one station of known azimuth or P waves of earthquakes.
- The method needs waves longer than 2.6 times the distance to several neighbours. If the errors are large, lower `cc.fmin_hz` and run `swant clean` again.
- A strong source of noise inside the array turns the motion around itself. Use other days or quieter hours then.

## See also

- Method: [Methods 5b](../methods/5b_love_waves.md#azimuths-from-the-noise-swant-orient)
