# Check the azimuths of horizontal channels

[中文](azimuths.zh.md) | English

## What it does

`swant orient` compares the horizontal records of neighbouring stations and finds the instruments whose azimuth disagrees with the others, whose channels are exchanged, or that have a dead channel. It changes nothing.

## When to use it

- Before every run with [Love waves](love_waves.md), and before a [joint inversion](joint_inversion.md).
- Not for vertical records, and not when the stations are so far apart that no waves of the band are longer than 2.6 times their distance: the answer is then `too few stations near`.

## How to run it

```bash
swant orient -c my.yaml
```

Run it after `swant clean`; one day is enough. It writes `5_orientation/data/orientation.csv` and a figure.

## What to look at

`turn_deg` is to be added to the azimuths given. `check` names what needs a look:

| `check` | Meaning |
|---|---|
| `turned` | off by more than 10° and more than twice its error; the neighbours are not |
| `turned like its neighbours` | a group of stations: one field party, or unlike ground or a local source of noise rather than the instrument |
| `reversed` | the channels are exchanged, or one of them has the wrong sign |
| `one channel weak or dead` | leave the station out |
| `too few stations near` | no answer |

Look at the field notes before changing an azimuth: put the corrected ones into a [StationXML file](../files.md#azimuths-without-responses) and run `swant clean` again. In panel (c) of the figure the products should follow J₀.

## Limits

- A turn of the whole array, such as a forgotten magnetic declination, cannot be seen. One station of known azimuth, or P waves of earthquakes, are needed for that.
- It needs low frequencies, whose wavelengths exceed 2.6 times the distance to several neighbours. With `data.response` the records are filtered to the correlation band; lower `cc.fmin_hz` before `swant clean` if the errors are large.
- A source of noise inside the array turns the motion around itself. As strong as half of all other waves 3 km away, at all frequencies, it caused errors up to 10°; equally strong, the result was useless. Use other days, or a quieter part of the day, then.

## See also

- Example: [Love waves and Vsh](../examples/love.md)
- Principle and tests: [methods section 5b](../methods/5b_love_waves.md#azimuths-from-the-noise-swant-orient)
- Azimuths in a StationXML file: [Input files](../files.md#azimuths-without-responses)
