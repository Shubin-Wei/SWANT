# Clock errors

[中文](clocks.zh.md) | English

A clock error shifts every cross-correlation involving that station: the causal arrival (positive lag) moves later and the acausal arrival moves earlier by the same amount. `swant clock` checks all stations relative to the array median after `swant cc` and changes no data.

![Clock offsets by station and time window](../figures/gallery/clocks.png)

*Synthetic 36-station array over 30 days with one constant offset, one linear drift and one mid-deployment step jump. Top: clock offsets across time windows, sorted by largest absolute offset. Bottom: time series for all stations (grey: unflagged; colour: flagged), with dashed lines at ± the quarter period of the upper correlation frequency.*

## Commands

```bash
swant clock -c my.yaml                  # after swant cc
```

The results are written to `output/5_clock/data/`:

- `clocks.csv`: one row per station and time window (`offset_s`, `error_s`, temporal shift `var_s`, `var_error_s`, `n_pairs`).
- `stations.csv`: one row per station (`mean_offset_s`, `mean_error_s`, `max_abs_offset_s`, `drift_range_s`, dates, `check`).
- `bands.csv`: the frequency bands, window length, two-sided SNR pass share, residual rms and quarter period used.

| `check` | Meaning |
|---|---|
| `offset` | static offset exceeds 3σ and the quarter period `1 / (4 fmax)` |
| `drift/jump` | peak-to-peak temporal change across windows exceeds 3σ and the quarter period `1 / (4 fmax)` |
| `too few pairs` | station is not connected to the main array by eligible pairs |

## Method

When daily correlation files are present (`2_cc/data/days/*.h5`), `swant clock` runs two steps:

1. **Temporal shifts against the full-stack reference correlation (RCF)** (Hable et al. 2018, Sec. 3.2–3.3): measures how each time window shifts relative to the full stack, keeps pairs with `CC >= 0.85 * CC_av`, and inverts with `CC²` weights. Because stationary uneven noise illumination affects the window and the RCF in the same way, it cancels out.
2. **Causal–acausal time symmetry on the aligned stack** (Weemstra et al. 2021, Sec. 5–7; Naranjo et al. 2024, OCloC, Sec. 2.2–2.6): pairs at least 1.5 wavelengths apart with two-sided SNR ≥ 5 are inverted iteratively from coarse to fine bands with distance weights to estimate the static offset.

Without daily files (for example correlations imported from external files), only step 2 is run on `stack.h5` and `clocks.csv` reports one window (`all`). One-sided correlations are rejected because they carry no causal–acausal symmetry.

## Notes

- A common shift of the whole array cannot be seen here; offsets are relative to the array median.
- In symmetric stacking of equal-amplitude branches, a shift τ multiplies the waveform by `cos(2πfτ)`: below the quarter period `1 / (4f)` only the amplitude drops, while beyond it the phase flips sign. When the two branches have unequal amplitudes, even smaller shifts bias the phase velocity.
- When fewer than half of the distance-eligible pairs pass two-sided SNR ≥ 5, the noise field may be strongly one-sided and static offsets can be biased by noise directionality; the log warns and temporal `drift/jump` estimates are more reliable.
- Both Rayleigh (`ZZ`) and Love (`TT`) two-sided correlations are supported.

[Azimuths of horizontal channels](azimuths.md) · [Commands](../commands.md)
