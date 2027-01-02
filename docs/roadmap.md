# Roadmap

[中文](roadmap.zh.md) | English

Functions that may be added to SWANT. Suggestions and questions are welcome as [issues on GitHub](https://github.com/Shubin-Wei/SWANT/issues).

## Planned

**Bayesian inversion.** The distribution of Vs at each point instead of one model, with its uncertainty ([Bodin et al. 2012](https://doi.org/10.1029/2011JB008560); [Zhang et al. 2018](https://doi.org/10.1093/gji/ggy362)).

**Eikonal and Helmholtz tomography.** Phase-velocity maps from the gradient of the travel-time field, for dense arrays of hundreds of stations ([Lin et al. 2009](https://doi.org/10.1111/j.1365-246X.2009.04105.x); [Lin & Ritzwoller 2011](https://doi.org/10.1111/j.1365-246X.2011.05070.x)).

**Ratio of horizontal to vertical amplitude.** Ellipticity of Rayleigh waves, which constrains the upper few kilometres below regional networks ([Lin et al. 2014](https://doi.org/10.1093/gji/ggu160); [Berg et al. 2018](https://doi.org/10.1029/2018JB016269)).

**Changes of velocity with time.** Monitoring with daily correlations. SWANT already exports them as SAC files for other programs, see [Correlation](features/correlation.md#export-to-sac).

**Higher modes in the inversion.** Joint inversion of the fundamental and the first higher mode for dense arrays ([Wu et al. 2020](https://doi.org/10.1029/2019JB018213)).

**Attenuation.** Maps of Q from the decay of the amplitudes across dense arrays.

## Under consideration

- Joint inversion with receiver functions, body-wave travel times or gravity.
- Group velocities in the joint inversion of Rayleigh and Love waves.
- Correction of Love waves for uneven noise.
- Export of correlations and models for waveform tomography.

## How to take part

[Contributing](contributing.md) explains how to report a problem and how to change the code.

```{toctree}
:hidden:

contributing
architecture
```
