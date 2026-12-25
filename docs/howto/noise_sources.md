# Find noise sources near the array

[中文](noise_sources.zh.md) | English

## What it does

Correlations of noise give the wave between two stations when the noise comes from far away and from many directions. A strong source inside the array or beside it (a plant, a mine, a road, a waterfall) breaks this: most pairs then also record a wave that arrives before the direct one. `swant sources` searches for such sources in the stacked correlations, band by band, gives their places and lists the paths they disturb. It is optional, runs after `swant disp`, and changes nothing: neither the correlations nor the velocities are corrected.

## When to use it

- Some of the pairs show an arrival before the surface wave in `ccf_sections.png`, or you know of a plant, a road or a mine in or beside the array.
- `swant disp` warns that the positive and the negative lags differ.
- Not for a line array, which cannot tell a source from its mirror image, nor for Love waves: the command stops.

## How to run it

```bash
swant sources -c my.yaml
```

There is nothing to set. For a source that is active only part of the time, set `data.start_date` and `data.end_date` in a copy of the configuration with another `output_dir`, and run the steps from `swant cc` for each part.

## What to look at

In `5_sources/figures/sources.png` a cross marks what stands out above what noise without a local source produces. The line around it is the focal spot; the place is not known better than that. It is a *source or a scatterer*: a stack of correlations cannot tell which. No cross means no local source strong enough to be seen, not that there is none.

![Local sources in synthetic correlations](../figures/noise_sources.png)

*Synthetic correlations of 60 stations with a source inside the array that gives 15 % of the energy of the records. Top: fit of a source at every point; bottom: fit of plane waves by the azimuth they come from.*

Then look at `affected_paths.csv`, the pairs on which the wave of the source comes before the direct one, and at `velocity_factor` in `sources.csv`: far from 1, the velocity or the place is doubtful.

What can be done:

- Compare the affected paths with the map of residuals, and the velocities of a part of the data without the source, if there is one.
- `disp.direction_correction` takes all noise for distant and does not correct a local source.
- Removing the source from the correlations by separating eigenvectors (Sergeant et al. 2020) is not offered: those authors report a lower signal-to-noise ratio and spurious arrivals that remain. Locating the source and measuring the velocity together (Zhang et al. 2022) gives one curve for the whole array, not one per path.

## Limits

What a source does to the correlations:

A source far away sends nearly plane waves, and those in line with a pair give the arrival r/c. A source close by, at distances r_A and r_B from the two stations, gives an arrival at |r_B − r_A|/c. This is earlier than r/c unless the source lies on the line through the stations, outside the segment between them, so it appears as a wave that is too fast or, near zero lag, as a false arrival. A source that is steady in time stays in the stack however many days are added.

Published examples: on a glacier with a meltwater shaft inside a 13-station array, false arrivals dominated the correlations at 2.5–6 Hz; leaving out its eigenvector and equalizing the others lowered the signal-to-noise ratio and did not remove all of them ([Sergeant et al. 2020](https://doi.org/10.5194/tc-14-1139-2020), section 4). In synthetic and urban data, sources beside a nearly linear array distorted and broke the dispersion images of methods that assume plane waves ([Zhang et al. 2022](https://doi.org/10.1016/j.jappgeo.2022.104755)).

What the search finds and misses (how often, on synthetic data: [methods section 3b](../methods/3b_noise_sources.md#accuracy-on-synthetic-data)):

- A source inside the array that gives 5 % of the energy of the records was named in 32 % of the synthetic sets, one of 10 % in 92 %; beside the array 5 % and 46 %, and 72 % at most for stronger ones.
- One velocity is used for the whole array. Lateral variation lowers B, shifts the place slightly and raises the limit, so weak sources are missed.
- The best point inside and the best point beside the array are rivals of each other. Two sources of similar strength, one inside and one beside, can therefore hide each other; look at the map as well, not only at the crosses.
- The stack is an average over time. A source active for a small part of it is weakened accordingly.
- A single scatterer in even noise was seldom named in the synthetic tests; one that is lit from a preferred direction can appear as a source.
- Rayleigh waves only (vertical component). Love waves would need the horizontal components turned across the direction from every trial point (Gal et al. 2018); the stack holds only those turned across the paths.
- A source beside the array is less certain than one inside. A sharp velocity contrast outside the array bends the distant noise, and the bent waves can look like a nearby source; the velocities measured between the stations do not show such a contrast, so the limit cannot allow for it.
- The time grows with the number of stations squared and with (aperture / wavelength)³: 60 stations and an aperture of 25 of the shortest wavelengths took 3 minutes on 11 cores.

## See also

- Example: [A noise source inside the array](../examples/noise_sources.md)
- Principle and accuracy: [methods section 3b](../methods/3b_noise_sources.md)
- Files written: [Output files](../files.md#output-files)
- Noise from far away but from one side: [Correct for noise from one side](noise_direction.md)
