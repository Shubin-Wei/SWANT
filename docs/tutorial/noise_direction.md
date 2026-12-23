# Uneven noise sources (optional)

[中文](noise_direction.zh.md) | English

Noise that comes mostly from one side makes some paths too fast and others too slow. On an areal array SWANT can estimate where the energy comes from and take the bias off the phase velocities of Rayleigh waves.

1. Look at `2_cc/figures/noise_direction.png`. The correction matters when nearly all of the energy comes from one or two sectors; with a ring that is unevenly but smoothly filled the bias is small to begin with.
2. Switch it on and measure again. The step then takes about two to five times as long:

   ```yaml
   disp:
     direction_correction: true
   ```

   ```bash
   swant disp -c my.yaml
   ```

3. Compare the curves with those of the first run (keep a copy of the first `3_disp`). `measurements.h5` holds the bias taken off each value (`direction_bias`) and the estimated energy (`noise_energy`).

It needs at least 90 accepted pairs at a frequency. It assumes that the sources are far away: a strong source inside or near the array is not described. Group velocities, Love waves and line arrays are not corrected. It has been checked on synthetic data and on one measured array ([methods section 10](../methods/10_tests.md)); the principle and the size of the effect are in [methods section 5](../methods/5_dispersion.md#uneven-noise-sources-phase-only).
