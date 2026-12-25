# 4. Invert the travel times

[中文](4_inversion.zh.md) | English

Choose `inv.band_hz` from the reliable portion of the phase curves and their pair counts. By default SWANT inverts phase travel times, fits a 1-D starting model to the median dispersion and derives the horizontal spacing and depth nodes. Choose a physically justified `inv.vp_vs_ratio` or starting model if independent site information is available ([methods, section 8](../methods/8_limits.md)).

```bash
swant inv -c my.yaml
```

The log gives the minimum pairs per period (5–50, depending on the number of pairs) and the periods retained (at least two per selected velocity kind and three in total). If coverage is insufficient, return to dispersion. During iterations it reports the stages `depth kernels and travel times`, `solving the linear system (LSMR)` and residuals. Each stage can take time without new lines. The line `end of the iterations` says whether the inversion converged; after `NOT CONVERGED` with all iterations used, raise `inv.iterations` and compare.

## Look at the results

| Inspect in `output/4_inv/` | What to look for and how to respond |
|---|---|
| `figures/start_model.png`, `data/start_fit.csv` | (a) The average measured dispersion (dots) and the curve of the starting model: a poor fit calls for revisiting the measurement band, material properties and starting model. (b) The starting model with the median and the 16–84 % range of the final model: how far the inversion moved from its start. The table gives the number of pairs per period. |
| `figures/residuals.png`, `data/residuals.csv` | Compare starting and final RMS residuals on common retained data and the counts per period. Investigate persistent poor fits by checking dispersion at those periods. |
| `figures/paths.png` | Check where paths constrain the model. A line array shows paths and depth sensitivity along the line. |
| `figures/slices.png`, `figures/section_A.png`, `figures/section_B.png` | Inspect coherent structures in the sampled region (a line array shows section A only; the vertical exaggeration, V.E., is printed on the sections). Compare with `data/vs_model.csv` and its DWS (derivative weight sum, sum of absolute travel-time derivatives for a model node); zero DWS at an inverted node indicates no direct data sensitivity. The last depth is a fixed half-space. Each slice has its own colour range, stretched to its velocities: read the numbers on the colour bar, since variations of 1–2 % also fill the whole scale. |

Read the shortest wavelength and shallowest constrained depth (approximately one third to half of that wavelength) in the log. Shallower nodes mainly represent an average velocity. Interpret structures at depth with resolution tests.

Before you interpret the strength of the anomalies, [choose the smoothing weight](smoothing_weight.md). The principles are in [methods section 6](../methods/6_inversion.md).
