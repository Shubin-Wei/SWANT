# Phase-velocity maps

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

## Result

![True and recovered phase-velocity maps at three periods, and their resolution](../../examples/methods/maps/figures/maps.png)

*(a–c) True phase velocity at three periods, in percent of its median. (d–f) The maps of `swant maps`. (g–i) Their resolution: the width of the area a value is an average of.*

SWANT's own figures are in `output/5_maps/figures/`.

- Neighbouring periods look similar and change gradually. The basin fades towards long periods, because longer waves reach below it.
- From 0.67 to 2 s the maps correlate with the true ones by 0.72–0.89 and recover 56–73 % of the amplitude.
- White spots in (g–i) are places no ray resolves, also inside the array. At short periods the first arrival goes around the slow basin.

## See also

- [Map phase and group velocities](../howto/velocity_maps.md)
- [Methods 6c](../methods/6c_period_maps.md)
- [Regional network](regional.md)
