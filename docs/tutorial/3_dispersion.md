# 3. Measure dispersion

[中文](3_dispersion.zh.md) | English

Dispersion describes how wave speed varies with frequency. Phase velocity c is the speed of phase propagation; group velocity U is the speed of the wave packet. The reference curve guides the selection of the fundamental Rayleigh mode and the phase-cycle branch. By default a frequency–Bessel (F-J) spectrum displays coherent energy as frequency versus phase velocity.

## Choose the band

| Band setting | What it controls |
|---|---|
| `cc.fmin_hz`, `cc.fmax_hz` | Correlation processing band. |
| `disp.fmin_hz`, `disp.fmax_hz` | Measurement frequencies, derived inward from the CC band by default. |
| `disp.fj_band_hz` | Frequency range of the F-J reference; its coverage also limits measurements when F-J is the reference. |
| `inv.band_hz` | Accepted measurements selected for inversion. |

For the first F-J spectrum, use all pairs by default. If distant pairs contribute mainly noise, set `disp.fj_max_distance_km` using the visible arrivals in `ccf_sections.png` (this only limits F-J; retain pairs at two or more distinct distances).

## Run it

```bash
swant disp -c my.yaml
```

During measurement the log reports the F-J reference and `pairs measured: n / N`, followed by phase travel-time spatial quality control and plotting. If there are fewer than three sub-stacks, default jackknife QC stops dispersion. Check recording coverage and choose a shorter `cc.substack_hours`, then rerun CC. See [How `swant init` chooses its suggestions](../init_rules.md#band-lag-segment-and-sub-stack-length).

## Look at the results in this order

Inspect the following in `output/3_disp/` in order.

1. **`figures/fj_reference.png`** — The black curve must follow a physically plausible fundamental-mode ridge.

   ![Reading the F-J reference spectrum](../figures/fj_guide.png)

   - The fundamental-mode ridge usually lies below the higher modes (labelled in the figure). Distinguish it from low-velocity noise lobes and spatial aliases using ridge continuity, CC arrivals and available prior information.
   - If an automatic pick follows the wrong ridge, choose points on the fundamental mode. Edit this key in the existing `disp` section, keeping the other settings, for example:

     ```yaml
     disp:
       fj_points: [[0.45, 2.6], [2.0, 1.4]]
     ```

     Replace these coordinates with [frequency_Hz, phase_velocity_km/s] points from your own figure. A red cross marks each guide, and a filled circle its snapped peak. If a guide snaps to an unintended peak, move it to a clearer part of the ridge.
   - If the ridge breaks up or becomes spatially aliased (as above 2 Hz in panel b), restrict `disp.fj_band_hz` to the clear band. A line-array alias warning in the log helps choose this limit. If no reliable ridge exists, [supply a trusted model or curve](../howto/reference.md).
   - Rerun dispersion after changing the reference and inspect the figure again. See [methods, section 4](../methods/4_reference.md) for reference construction.

   `figures/reference_check.png` compares the reference with the curve integrated from the measured group velocities ([methods, section 4](../methods/4_reference.md)). After a warning in the log, look at the ridge at the frequencies named; no warning does not prove the reference right.
2. **`figures/phase_curves.png`, `figures/group_curves.png`** — Look for coherent curves, a plausible median and sufficient pair counts (lower panel) in the target band. Large deviations from the reference or abrupt jumps may indicate phase-cycle errors. Check the 16–84% range and `data/median_vs_reference.csv` against the reference. Smooth curves close to the reference can still contain cycle errors.

3. **`figures/rejections.png`** — Inspect the dominant rejection causes (dark grey is the accepted share). The plot assigns each pair with correlation data to one category per frequency and velocity type; log counts include all flagged causes.

   | Cause | What to check |
   |---|---|
   | `path_short` | Compare with the available path lengths; short paths commonly limit the low frequencies. |
   | `snr`, `no_arrival` | Check CC arrivals, timing and the reference arrival window. |
   | `no_reference` | Check the frequency range covered by the reference. |
   | `cycle_ambiguous`, `phase_slip`, `tomographic_residual` | Check the fundamental ridge, continuity of phase picks and spatial consistency. |
   | `jackknife` | Check the temporal coverage and the repeatability of the sub-stacks. |

   Phase and group velocities have separate quality checks. Retain the thresholds initially. The full reason definitions and pair-wise diagnostic example are in [Input and output files](../files.md#why-a-value-was-rejected).

4. **`figures/pair_*.png`** — For the example pairs, group picks should follow coherent energy ridges and phase picks continuous phase crests. Check the waveform arrival windows. These figures sample pairs with accepted phase measurements; other pairs can be examined in the stored measurements and exported correlations.

## Refine and compare

After the first pass, use the CC arrivals, fundamental ridge and group wave packets to refine `data.velocity_range_kms` if appropriate. Ensure that the arrival windows retain the slow group arrivals. A change of velocity range alone allows direct rerunning of dispersion; redraw or rerun CC to update its diagnostic figures. To shorten the correlation lag or segment, follow the [window rules](../init_rules.md#band-lag-segment-and-sub-stack-length) and retain the late-lag noise window, then rerun CC and dispersion. If only the measurement band needs narrowing, change `disp.fmin_hz` and `disp.fmax_hz`.

When comparing reruns, the line `against the previous dispersion.csv` reports new and lost values and the proportion of commonly accepted phase travel times that moved by more than half a period (possible cycle-count changes). Inspect the reference and the affected frequency range; if uncertainty remains, exclude the affected band from inversion or increase `disp.reference_error` to restrict anchoring to shorter paths.

Continue when the reference, dispersion curves and coverage are suitable for inversion. `data/dispersion.csv` contains pair-frequency rows with at least one accepted velocity; rejected velocity fields are blank. `measurements.h5` stores the measurements and rejection flags, and `reference.csv` records the reference.

To see the measured velocities as maps before any inversion for depth, run `swant maps` ([methods section 6c](../methods/6c_period_maps.md)); this is optional.

The principles are in [methods section 4](../methods/4_reference.md) (reference curve) and [methods section 5](../methods/5_dispersion.md) (measurement).
