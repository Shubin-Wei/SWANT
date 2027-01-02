# Assumptions

[中文](limits.zh.md) | English

SWANT images the ground from the fundamental mode of surface waves in ambient noise. This page lists what the results rest on, how a departure shows, and what to do about it.

## At a glance

| Assumption | How a departure shows | What to do |
|---|---|---|
| Noise from many directions, far away | some paths too fast, others too slow | [correct for noise from one side](features/dispersion.md#noise-from-one-side) |
| No strong source inside or beside the array | arrivals before the surface wave | [find noise sources](features/correlation.md#noise-sources-near-the-array) |
| The fundamental mode dominates | a second ridge on the F-J spectrum | [see below](#higher-modes) |
| Level ground | velocities too low | [topography](features/dispersion.md#topography) |
| No attenuation | Vs from high frequencies too high | [attenuation](features/inversion.md#attenuation) |
| Structures wider than the wavelength | small bodies too weak | [travel times of waves](features/inversion.md#structures-as-small-as-the-wavelength) |
| One reference curve suits all pairs | few pairs accepted | [reference curve](features/dispersion.md#reference-curve) |
| Vsv equals Vsh | one Vs does not fit both waves | [joint inversion](features/inversion.md#radial-anisotropy) |

## Higher modes

SWANT measures the fundamental mode. Where the first higher mode is about as strong and arrives at the same time, the measured phase is a mixture. The two modes separate only over a distance of about 2π / (k₀ − k₁), with k₀ and k₁ their wavenumbers.

Over sediments on hard rock, vertical records can change from one mode to the other at some frequency, without a visible break in the ridge of the F-J spectrum. Below that frequency the reference is then too fast, and so is the deep part of the model. If you have horizontal channels, compare with Love waves, which often show one continuous ridge. [Correcting for the first higher mode](features/dispersion.md#first-higher-mode) helps where both modes can be modelled.

## Cycle counts

The number of cycles of the phase is chosen with the reference curve. A pair that crosses a strong anomaly can differ from the reference by more than `disp.reference_error`, and its count can then be off by one. The velocity error is about one wavelength divided by the length of the path, similar to a real anomaly. Groups of parallel curves in the [figure of all pairs](tutorials/regional.md#dispersion) are the sign to look for.

## Errors of the velocities

The errors in `dispersion.csv` come from the variation between sub-stacks. They describe how well a measurement repeats in time. Effects that are the same every day are not in them: a wrong reference or cycle count, uneven noise, a steady source near the array. `swant disp` warns of frequencies at which the positive and negative lags disagree, which is a sign of the last two.

To test the measurements, run `swant disp` on two parts of the dates and compare the results.

## Vp/Vs and density

Vp and density follow from Vs by the relations of Brocher (2005). In very soft ground (Vs 0.25–0.4 km/s) they give Vp/Vs of 4.2–5.7, typical of water-saturated sediments. For dry ground set a constant with `inv.vp_vs_ratio`, for example 1.8. The choice has little effect on Vs near the surface and more at depth, where the scatter of Vp seen in boreholes (Nagashima & Kawase 2021) can change Vs by up to about a quarter.

## The shallowest layer

Above a depth of about a third of the shortest wavelength, the data fix the mean Vs but not its change with depth. `swant inv` prints this wavelength. Read the nodes above that depth as the average of the layer; where the velocity rises steeply from the surface, the surface node is too fast. Boreholes or active-source surveys can be used through `inv.start_model_file`.

## Resolution at depth

Long waves sense deep layers, and fewer paths are long enough for them. Structures at depth therefore appear wider, weaker and less certain in depth than those near the surface. Test the size of a structure with a [checkerboard](features/tests.md#checkerboard), and look at the [averaging kernels](features/tests.md#averaging-kernels-and-errors) before you give its depth.

## Group velocities

A group velocity depends on the width of the filter: a wide one mixes the arrivals of neighbouring frequencies, a narrow one cannot separate close arrivals. Group velocities are therefore less accurate than phase velocities. Their travel times are computed along rays in the group-velocity map, a very close approximation of the exact path.

## Imported curves

Imported curves must be fundamental-mode curves between two stations that you have already accepted. Without the waveforms SWANT cannot check the cycle counts, the direction of the noise, higher modes or the errors. `log.txt` compares the curves with the expected velocities and with each other; look at the maps of each period and at the residuals of the inversion as well. `swant sources`, the corrections for direction and higher modes, and topography need the correlations.
