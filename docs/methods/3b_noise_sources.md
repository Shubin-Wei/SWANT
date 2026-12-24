# 3b. Local noise sources (`swant sources`)

[中文](3b_noise_sources.zh.md) | English

**What it does.** Correlations of noise give the wave between two stations when the noise comes from far away and from many directions. A strong source inside the array or beside it (a plant, a mine, a road, a waterfall) breaks this: most pairs then also record a wave that arrives before the direct one. `swant sources` searches for such sources in the stacked correlations, band by band, gives their places and lists the paths they disturb. It is optional, runs after `swant disp`, and changes nothing: neither the correlations nor the velocities are corrected.

**How to read the result.** In `5_sources/figures/sources.png` a cross marks what stands out above what noise without a local source produces. The line around it is the focal spot; the place is not known better than that. It is a *source or a scatterer*: a stack of correlations cannot tell which. No cross means no local source strong enough to be seen, not that there is none.

![Local sources in synthetic correlations](../figures/noise_sources.png)

*Synthetic correlations of 60 stations with a source inside the array that gives 15 % of the energy of the records. Top: fit of a source at every point; bottom: fit of plane waves by the azimuth they come from.*

```bash
swant sources -c my.yaml
```

There is nothing to set. For a source that is active only part of the time, set `data.start_date` and `data.end_date` in a copy of the configuration with another `output_dir`, and run the steps from `swant cc` for each part.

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

## What can be done

- Compare the affected paths with the map of residuals, and the velocities of a part of the data without the source, if there is one.
- `disp.direction_correction` takes all noise for distant and does not correct a local source.
- Removing the source from the correlations by separating eigenvectors (Sergeant et al. 2020) is not offered: those authors report a lower signal-to-noise ratio and spurious arrivals that remain. Locating the source and measuring the velocity together (Zhang et al. 2022) gives one curve for the whole array, not one per path.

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

## Limits

- One velocity is used for the whole array. Lateral variation lowers B, shifts the place slightly and raises the limit, so weak sources are missed.
- The best point inside and the best point beside the array are rivals of each other. Two sources of similar strength, one inside and one beside, can therefore hide each other; look at the map as well, not only at the crosses.
- The stack is an average over time. A source active for a small part of it is weakened accordingly.
- A single scatterer in even noise was seldom named in the synthetic tests; one that is lit from a preferred direction can appear as a source.
- Rayleigh waves only (vertical component). Love waves would need the horizontal components turned across the direction from every trial point (Gal et al. 2018); the stack holds only those turned across the paths.
- A source beside the array is less certain than one inside. A sharp velocity contrast outside the array bends the distant noise, and the bent waves can look like a nearby source; the velocities measured between the stations do not show such a contrast, so the limit cannot allow for it.
- The time grows with the number of stations squared and with (aperture / wavelength)³: 60 stations and an aperture of 25 of the shortest wavelengths took 3 minutes on 11 cores.

## Sources

- Corciulo, M., Roux, P., Campillo, M., Dubucq, D., & Kuperman, W. A. (2012). Multiscale matched-field processing for noise-source localization in exploration geophysics. *Geophysics*, 77(5), KS33–KS41. [doi:10.1190/geo2011-0438.1](https://doi.org/10.1190/geo2011-0438.1)
- Gal, M., Reading, A. M., Rawlinson, N., & Schulte-Pelkum, V. (2018). Matched field processing of three-component seismic array data applied to Rayleigh and Love microseisms. *JGR: Solid Earth*, 123, 6871–6889. [doi:10.1029/2018JB015526](https://doi.org/10.1029/2018JB015526)
- Rost, S., & Thomas, C. (2002). Array seismology: methods and applications. *Reviews of Geophysics*, 40(3), 1008. [doi:10.1029/2000RG000100](https://doi.org/10.1029/2000RG000100)
- Sergeant, A., et al. (2020). On the Green's function emergence from interferometry of seismic wave fields generated in high-melt glaciers: implications for passive imaging and monitoring. *The Cryosphere*, 14, 1139–1171. [doi:10.5194/tc-14-1139-2020](https://doi.org/10.5194/tc-14-1139-2020)
- Sijtsma, P. (2007). CLEAN based on spatial source coherence. *International Journal of Aeroacoustics*, 6(4), 357–374. [doi:10.1260/147547207783359459](https://doi.org/10.1260/147547207783359459)
- Zhang, H., Mi, B., Xi, C., Liu, Y., Guan, B., & Ning, L. (2022). Extraction of surface-wave phase velocities from ambient noise in the presence of local noise sources based on matched-field processing. *Journal of Applied Geophysics*, 204, 104755. [doi:10.1016/j.jappgeo.2022.104755](https://doi.org/10.1016/j.jappgeo.2022.104755)

Snieder (2004) is in the [references](../references.md).
