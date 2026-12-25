# Maps of phase velocity

[中文](maps.zh.md) | English

`swant maps` inverts the travel times of each period for a map of velocity, without any step to depth. The example compares the maps of the quick example with the true ones.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| the measurements of the [quick example](quick.md) | 40 s | 0.4 GB | 2 MB |

## Run it

After the quick example, on its work folder:

```bash
bash examples/methods/maps/run.sh /path/to/quick 8
```

## What you should see

![True and recovered phase-velocity maps at three periods, and their resolution](../../examples/methods/maps/figures/maps.png)

*(a–c) True phase velocity at three periods, in percent of its median. (d–f) The maps of `swant maps`. (g–i) Their resolution: the width of the area a value is an average of.*

SWANT's own figures, with the maps of up to 12 periods and the fit, are in `output/5_maps/figures/`.

- Neighbouring periods show similar maps that change gradually; the basin fades with the period, because longer waves reach below it.
- From 0.67 to 2 s the maps correlate with the true ones by 0.72–0.89 and recover 56–73 % of the amplitude.
- The resolution is about 1 km at 0.67 and 1 s and 1.7 km at 2 s under the stations and coarser at the edges.

## What not to trust

- White spots in (g–i), also inside the array: no ray resolves the ground there. In the middle of the basin at the shortest periods the first arrival goes around the slow ground, and the map shows it less slow than it is, or fast.
- The shortest period, which few pairs reach.
- The maps as a model of depth. A period is not a depth.

**See also**: [Map phase and group velocities](../howto/velocity_maps.md) · [methods section 6c](../methods/6c_period_maps.md) · [regional network](regional.md)
