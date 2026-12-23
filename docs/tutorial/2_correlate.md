# 2. Cross-correlate and stack

[中文](2_correlate.zh.md) | English

```bash
swant cc -c my.yaml
```

CC splits the cleaned recordings into overlapping segments, screens and whitens them, then correlates the two records of each pair. Stacking combines the correlations over time to enhance repeatable arrivals. Sub-stacks preserve temporal information for the dispersion uncertainty estimate.

Watch the completed days (`day ... [n/N]`), followed by stacking and plotting. Check the station and pair counts and the `segments not used ... per station` and `robust stack` log lines.

## Look at the figures

| Inspect in `output/2_cc/figures/` | What to look for and how to respond |
|---|---|
| `ccf_sections.png` | In each band, coherent arrivals should move away from zero lag as distance increases, broadly between the velocity guides. Note the distances at which surface waves remain visible, checking the distance and lag limits of each panel. Repeated vertical stripes may indicate narrowband interference. Weak far-offset arrivals at high frequencies are common. |
| `ccf_spectrum.png` | Inspect prominent narrow peaks relative to the local background and the spectral-line warnings in the log. If interference is identified, set `cc.notch_hz` to the appropriate suggested [centre frequency, half-width] pairs, rerun CC and compare the spectrum and arrival moveout. |
| `ccf_time_*.png` | Selected pairs in the middle band: the stack above the sub-stacks against time. Grey shading marks expected signal arrivals, blue the late-lag noise window. Arrivals that stay at the same lag through the record indicate repeatability. The `robust stack` log reports downweighting in the final stack. |
| `noise_direction.png` | Areal arrays: beam power of the noise against the azimuth it comes from and its slowness (radius). Surface waves form a ring at 1/phase velocity; a ring filled on one side indicates directional noise and possible velocity bias (`disp.direction_correction: true` estimates and removes it; [methods section 5](../methods/5_dispersion.md)). Power at the centre is steep body waves or a signal common to the stations. |

If several pairs show anomalies on the same dates, examine the recording coverage in `1_clean/data/availability.csv`. Trim anomalous end days with `data.start_date` and `data.end_date`; for interior anomalies inspect robust downweighting and compare continuous intervals if necessary. Use `data.exclude_stations` for persistent station problems (use full names as in the station results table).

## Settings to decide here

Keep `disp.branch: symmetric` for the first measurements. It averages the positive-lag signal and the reversed negative-lag signal. The `branches` lines of the log report how many eligible pairs exceed the SNR threshold on both branches or only one. Consider `stronger` only when one branch dominates and the symmetric component yields few measurements. Directional noise can bias either choice.

If arrivals are clipped by the maximum lag, increase the lag and segment length and rerun CC. Otherwise continue to dispersion, using the first-pass reference and group arrivals to refine a broad initial velocity range ([step 3](3_dispersion.md)). See [How `swant init` chooses its suggestions](../init_rules.md#band-lag-segment-and-sub-stack-length) for the window rules, spectral diagnostics and stacking settings.

The principles are in [methods section 3](../methods/3_correlation.md).
