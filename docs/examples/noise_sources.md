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

## What you should see

![Search for the source; errors of the phase velocities without and with it](../../examples/methods/noise_sources/figures/noise_sources.png)

*(a) How well a source at each point explains the correlations; circle: the true source, cross: the one found. (b) Error of the phase velocities of all pairs, median and 5–95 %, without the source (quick example) and with it.*

SWANT's own figure is `output/5_sources/figures/sources.png`; `sources.csv` and `affected_paths.csv` beside it hold the place and the pairs disturbed.

- The source is found 0.27 km from its true place, less than a tenth of the wavelength in this band (3.5 km). Its ratio is 2.66, well above the limit of 1.11 that noise without a local source stays below.
- 250 of 255 paths are listed as disturbed: the whole measurement suffers, not a few pairs.
- The phase velocities get worse: the median error doubles, from 0.59 to 1.29 %, and the largest grow far more; 95 % of the values are within 2.2 % without the source and only within 23 % with it (b).

## What not to trust

- Any velocity of a disturbed path. `swant sources` changes nothing: it does not correct the correlations or the velocities.
- An empty map as proof that there is no local source. Weaker sources are often missed ([how often](../methods/3b_noise_sources.md#accuracy-on-synthetic-data)).
- The place to better than the bright spot around the cross.

**See also**: [Find noise sources near the array](../howto/noise_sources.md) · [methods section 3b](../methods/3b_noise_sources.md) · [noise from one side](noise_direction.md)
