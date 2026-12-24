# 10. What has been tested

[中文](10_tests.zh.md) | English

The table says for each function how far it has been checked: on synthetic data, where the right answer is known; on measured data, where one can only see whether the results repeat, fit together and agree with other work; and what has not been checked. An entry under "not checked" does not mean that it is wrong, but that you should look at the result more closely.

| Function | Synthetic data | Measured data | Not checked |
|---|---|---|---|
| `swant download` | – | Records and responses of 6 stations over 2 days from two data centres, processed on to the correlations | |
| Cleaning of vertical records (`swant clean`) | Records with gaps, glitches and a station without data | Local dense arrays, lines and a regional network of 68 stations | |
| Removal of the instrument response | Response with poles and zeros | 60 stations over 7 days with a flat response | Responses with FIR stages of the digitizer |
| Azimuths of horizontal components | Records of stations turned by known angles | 60 stations, azimuths from a StationXML file | Azimuths from the SAC headers of measured records |
| Check of the azimuths (`swant orient`) | Simulated noise with turned, reversed and dead instruments ([section 5b](5b_love_waves.md#checking-the-azimuths-swant-orient)) | 100 and 60 stations over 1–2 days, also with known errors added; 40 azimuths from P waves | Periods beyond 10 s; ocean-bottom instruments |
| Paths over topography (`data.topography`) | Simulations of the elastic wave equation in two dimensions, shortest paths, and correlations of an array in mountains ([section 5](5_dispersion.md#steep-ground-datatopography)) | | Measured data; Love waves; three-dimensional simulations |
| Correlation and stack (`swant cc`) | Waveforms against the exact Green's function ([section 9](9_accuracy.md)) | Local arrays and lines; a regional network at 5–40 s | |
| Reading correlations from files | Written and read again; 17 data sets, each read under right and wrong conventions: no convention was mistaken for another, but the check does not always decide | One published data set of Rayleigh and Love waves at crustal scale | Files of the ANCC product, of NoisePy and published empirical Green's functions; several hundred thousand pairs |
| Rayleigh phase and group velocities (`swant disp`) | Two arrays, layered and with structures ([section 9](9_accuracy.md)) | Local arrays and lines, by comparing two parts of the dates; 68 stations of the USArray Transportable Array, whose phase velocities at 6–35 s differ from those of [Ekström (2017)](https://doi.org/10.1016/j.pepi.2017.07.010) on the same pairs by at most 0.24 % in the median (scatter 0.5–1.0 %) | At the highest frequencies some values are off by a cycle where two wave packets arrive close together ([section 8](8_limits.md)) |
| Local reference along a line | Lines, layered and with structures | Two lines. On one the closure of station triples improved; on part of the other the reference changed to a faster branch at high frequencies | |
| Correction for uneven noise sources (`disp.direction_correction`) | Smooth and strongly one-sided noise, layered and with structures ([section 5](5_dispersion.md#uneven-noise-sources-phase-only)) | One array of 60 stations, where it changed the phase velocities by 0.20 % in the median; the inversion was not repeated with the corrected values | Sources inside or near the array; directions that change with time |
| Love phase and group velocities (`data.wave: love`) | Theoretical correlations and simulated records ([section 9](9_accuracy.md#love-waves-datawave-love)) | 60 stations over 7 days, and a published data set at crustal scale | |
| 3-D inversion of Rayleigh waves (`swant inv`) | Two arrays with structures ([section 9](9_accuracy.md)); forward calculation and results compared with the original programs | Local arrays and lines; a regional network at 6–35 s, not compared with published models | |
| 3-D inversion of Love waves | An areal array and a line. With its own starting model it is much less accurate than that of Rayleigh waves ([section 6](6_inversion.md#love-waves)) | 60 stations over 7 days, where it had not converged after 30 iterations; a published data set at crustal scale | |
| Inversion of group velocities (`inv.data: group`, `both`) | Rayleigh waves | | Group velocities of measured data; group velocities of Love waves |
| Joint inversion (`swant joint`) | An areal array and a line, isotropic and with ±10 % of anisotropy; the data were computed with the same forward calculation as in the inversion, which favours the result | Published travel times at 5–40 s: the anisotropy correlates with the published map with coefficients of 0.30–0.60, depending on depth. 60 stations over 7 days: the shallow values depend on the smoothing weights | Errors of the anisotropy: none are given |
| Checkerboard (`swant checker`) | An areal array and lines | Local arrays | |
| Checkerboard of the joint inversion (`--joint`) | Cells of 1 km, ±10 %, an areal array and a line ([section 7](7_resolution.md)) | 60 stations, cells of 1.5 and 3 km | |
| Averaging kernels (`swant resolution`) | Both examples: the final model agrees better with the true model averaged by the kernels ([section 7](7_resolution.md#averaging-kernels-swant-resolution)) | | Measured data; the kernels of a joint inversion are not available |
| L-curve (`swant lcurve`) | Both examples | Local arrays and lines. Of 24 curves, synthetic and measured, 4 have a bend sharp enough to be marked | |
| Python functions (`swant.api`) | The numbers of the commands, on all pairs of the areal example ([Python functions](../api.md)) | | Notebooks; line arrays |
