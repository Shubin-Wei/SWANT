# 3b. Local noise sources (`swant sources`)

[中文](3b_noise_sources.zh.md) | English

**What it does.** `swant sources` compares the stacked correlations with those of a source at every point of a grid and names the points that stand out. When to use it, how to read the figure and what it misses: [Find noise sources near the array](../howto/noise_sources.md).

## Matched-field processing

A source at distances Dᵢ and Dⱼ from two stations gives their correlation the spectrum exp[−ik(Dⱼ − Dᵢ)], k = 2πf/c. For every point of a grid the measured spectra Cᵢⱼ are compared with that of a source there (the Bartlett processor: Corciulo et al. 2012; Sergeant et al. 2020; Zhang et al. 2022):

```math
B = \frac{\sum_{f}\sum_{ij}\mathrm{Re}\left[C_{ij}(f)\,e^{\,ik(D_j-D_i)}\right]}{\sum_{f}\sum_{ij}|C_{ij}(f)|}
```

B is 1 for one source in a uniform medium. Only phases are compared, as in Zhang et al. (2022). These papers start from the cross-spectral matrix of the records; the spectra of the stacked correlations are that matrix, so the records are not needed. With plane waves in place of the point, the same formula is beamforming ([section 3](3_correlation.md#noise-direction)) and measures the distant noise.

- **Velocity.** The median of the accepted phase velocities of `swant disp` at each frequency, and the reference curve where fewer than 10 pairs were accepted. As a check, `velocity_factor` is the factor on this velocity, within 10 %, with which the source fits best. Far from 1, the velocity or the place is doubtful.
- **Bands.** Wavelengths from twice the smallest station spacing (no spatial aliasing; Sergeant et al. 2020) to the width of the array (Rost & Thomas 2002), within the band `swant disp` measured, split into bands of about an octave. The width is taken in the direction where the array is narrowest. Stations along a nearly straight line therefore have no band and the command stops: a line cannot tell a source on one side from its mirror image on the other, and a departure of less than a wavelength is too little to rely on.
- **Grid.** One aperture in every direction from the middle of the array, eight points per shortest wavelength. The frequencies of a band are c/(2 × aperture) apart, close enough for all delays within the array.

## When is a point a source?

Distant noise also has a best point, so its B alone says nothing. The best point inside the array (the convex hull of the stations) is compared with its rivals, the plane waves and all points not inside; the best point beside the array with the plane waves and all points not beside it. *Beside* means outside but near enough that the bent wave fronts can be told from a plane wave: a plane wave from there fits a source at that point less than half as well. Farther points count as distant.

The ratio has to exceed a limit that is computed for your array: the largest of 99 synthetic sets of correlations without a local source (a Monte Carlo test, wrong in about one band of 100 for each of the two places). They are distant noise crossing a random medium, at your stations and frequencies, as strong from every azimuth as the plane waves in your data say, with the random errors of your correlations (from their late lags). The random medium matters: lateral variation bends the plane waves, and bent waves can fit a point better than a plane wave. Its velocities scatter between the paths as much as the measured ones; the correlation length, which is not known, is drawn between one wavelength and half the aperture.

After a source is found, the part of the correlations that is coherent with it is subtracted and the search is repeated, at most three times, so that its side lobes are not taken for other sources (CLEAN based on source coherence, Sijtsma 2007). A further source must also have a larger B than any of the synthetic sets. Two sources less than half a wavelength apart are not separated.

## Focal spot and distance

The focal spot is where a single source at that place would give B > 1/2 with your stations and band. Inside the array it is about half a wavelength wide, the diffraction limit (Corciulo et al. 2012). Outside it is stretched away from the array. When it reaches the edge of the grid the distance is not resolved; then `sources.csv` gives only the azimuth (`place`: direction), and the figure an arrow. For sources farther away the azimuth of the strongest plane wave in the log is the answer.

## Which paths are disturbed

The wave of the source gives a pair an arrival at the lag |Dⱼ − Dᵢ|/c. When the source is in line with the two stations this is the direct wave r/c; otherwise it comes earlier. Within a quarter of a period of it, the two still add up; earlier, the source lies outside the stationary-phase zone of the pair (Snieder 2004) and its wave is a spurious arrival. `affected_paths.csv` lists the pairs beyond a quarter of a period, among those at least two wavelengths long, and the log their share by azimuth of the path. A source inside the array disturbs most paths; those that point at it are the ones left.

The list says where a spurious wave exists, not how much it changes a velocity. Where it is weak, or far enough ahead of the direct wave to be left out by the group window, the measured velocity is right.

## Accuracy on synthetic data

Correlations of 13 to 100 stations, with apertures of 2 to 14 wavelengths, one or two sources at random places, random errors of 5 % and velocities that vary either smoothly (rms 5 %) or in blocks with sharp edges (±6 %). The share is that of the source in the energy of the records; 111 sets for every share and place.

| Share of the source | Inside: named | Place off, median (95 %) | Beside: named | Azimuth off, median (95 %) |
|---|---|---|---|---|
| 5 % | 32 % | 0.08 (0.20) wavelengths | 5 % | too few |
| 10 % | 92 % | 0.06 (0.18) | 46 % | 1.2° (4.8°) |
| 20 % | 99 % | 0.06 (0.14) | 69 % | 1.6° (5.0°) |
| 40 % | 100 % | 0.06 (0.15) | 72 % | 1.7° (4.7°) |

- **False alarms.** In 555 sets of even noise no source was named inside the array; one beside it was named in 2 of 278 sets with smooth velocities and in 8 of 277 with sharp blocks. With noise from a preferred direction (111 sets): 1 inside; beside, none in smooth velocities and 7 of 56 in blocks.
- **Two sources** inside the array were both named in 160 of 166 sets, and a third that was not there in 5.
- **A scatterer** in even noise was named at its place in 1 of 166 sets.
- **Sources at 1.6 to 6 apertures** were named in 9 of 111 sets, nearly always as a direction only (azimuth off by 0.2–11°); in the others they counted as distant noise.

The papers cited are in the [references](../references.md).
