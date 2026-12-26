# Find noise sources near the array

[中文](noise_sources.zh.md) | English

A strong source inside the array or beside it, such as a plant, a mine, a road or a waterfall, adds arrivals that come before the direct wave. `swant sources` searches for such sources in the stacked correlations, gives their places and lists the paths they disturb. It is an optional step that changes no other result.

**Where it belongs:** after `swant disp`, before the inversion; Rayleigh waves, areal arrays.

## When to use it

- Some pairs show an arrival before the surface wave in `ccf_sections.png`.
- You know of a plant, a road or a mine in or beside the array.
- `swant disp` warns that the positive and the negative lags differ.

It works for areal arrays and Rayleigh waves.

## Run it

After `swant disp`; there is nothing to set:

```bash
swant sources -c my.yaml
```

## Look at the result

In `5_sources/figures/sources.png` a cross marks a place that stands out above what distant noise produces. The line around it shows how well the place is known.

![Local sources in synthetic correlations](../figures/noise_sources.png)

*Synthetic correlations of 36 stations with a source inside the array, the example below. Top: how well a source at every point fits; bottom: how well plane waves fit, by azimuth.*

- `affected_paths.csv` lists the pairs on which the wave of the source comes before the direct one. Compare them with the map of residuals.
- `sources.csv` gives a `velocity_factor` for each source. If it is far from 1, the place or the velocity is doubtful.

When a source is active only part of the time, set `data.start_date` and `data.end_date` in a copy of the configuration with another `output_dir`, run from `swant cc`, and compare the velocities with and without the source.

## Compared with a known source

The example adds a source inside the array to the records of the [quick start](../quickstart.md). It never stops and gives 20 % of their energy (3 min on 8 cores):

```bash
bash examples/methods/noise_sources/run.sh ../swant_quick ../swant_sources 8
```

![Search for the source; errors of the phase velocities without and with it](../../examples/methods/noise_sources/figures/noise_sources.png)

*(a) How well a source at each point explains the correlations; circle: the true source, cross: the one found. (b) Error of the phase velocities of all pairs, median and 5–95 %, without the source and with it.*

- The source is found 0.27 km from its true place; the wavelength is 3.5 km.
- 250 of 255 paths are listed as disturbed.
- The median error of the phase velocities rises from 0.59 to 1.29 %, and the limit for 95 % of them from 2.2 to 23 %. For such data use a period without the source, or leave out the disturbed paths.

*SWANT 4.0.0.*

## Notes

- A cross can be a source or a scatterer; stacked correlations cannot tell which.
- No cross means that no source is strong enough to be seen. A source that gives about 10 % or more of the recorded energy inside the array is usually found, one beside the array less often.
- Look at the whole map as well as at the crosses: two sources of similar strength can hide each other.
- A steady source stays in the stack however many days are added.
- The time grows with the number of stations squared: 60 stations take about 3 minutes on 11 cores.

## See also

- Method: [Methods 3b](../methods/3b_noise_sources.md)
- Distant noise from one side: [Correct for noise from one side](noise_direction.md)
