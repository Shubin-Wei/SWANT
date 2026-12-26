# A noise source inside the array

[中文](noise_sources.zh.md) | English

The records of the quick example with one more source inside the array, which never stops and gives 20 % of their energy. The example finds it with `swant sources` and shows what it does to the phase velocities.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: vertical records at 10 Hz, 36 stations; the results of the [quick example](quick.md) to compare with | 3 min | 0.5 GB | 0.3 GB |

## Run it

After the quick example:

```bash
bash examples/methods/noise_sources/run.sh /path/to/quick /path/to/noise_sources 8
```

## Result

![Search for the source; errors of the phase velocities without and with it](../../examples/methods/noise_sources/figures/noise_sources.png)

*(a) How well a source at each point explains the correlations; circle: the true source, cross: the one found. (b) Error of the phase velocities of all pairs, median and 5–95 %, without the source (quick example) and with it.*

SWANT's own figure is `output/5_sources/figures/sources.png`.

- The source is found 0.27 km from its true place, a small distance against the wavelength of 3.5 km.
- `affected_paths.csv` lists 250 of 255 paths as disturbed.
- The median error of the phase velocities rises from 0.59 to 1.29 %, and some values are off by much more (b). For such data, use a period without the source, or leave out the disturbed paths.

## See also

- [Find noise sources near the array](../howto/noise_sources.md)
- [Methods 3b](../methods/3b_noise_sources.md)
- [Noise from one side](noise_direction.md)
