# Clock errors

[中文](clocks.zh.md) | English

A clock error shifts every cross-correlation involving that station: the causal arrival (positive lag, energy travelling from station 1 to station 2) moves later and the acausal arrival moves earlier in reversed lag by the same amount. **Positive `offset_s` means timestamps are early (clock slow); add `offset_s` to the timestamps to correct them.** `swant clock` checks all stations relative to the array median after `swant cc` and changes no data.

![Clock offsets by station and time window](../figures/gallery/clocks.svg)

*Synthetic 36-station array over 30 days with one constant offset, one linear drift and one mid-deployment step jump. Top: clock offsets across time windows, sorted by largest absolute offset. Bottom: time series for all stations (grey: unflagged; colour: flagged), with dashed lines at ± the quarter period of the upper correlation frequency.*

## Commands

```bash
swant clock -c my.yaml                  # after swant cc
```

The results are written to `output/5_clock/data/`:

- `clocks.csv`: one row per station and time window (`offset_s`, `error_s`, temporal shift `var_s`, `var_error_s`, `n_pairs`; `+ = timestamps early`).
- `stations.csv`: one row per station (`mean_offset_s`, `mean_error_s`, `max_abs_offset_s`, `drift_range_s`, dates, `check`).
- `bands.csv`: the frequency bands, window length, two-sided SNR pass share, residual rms, quarter period, beamforming contrast `beam_db`, and measurable upper bound `max_offset_s`.

| `check` | Meaning |
|---|---|
| `offset` | static offset exceeds 3σ and the quarter period `1 / (4 fmax)` |
| `drift/jump` | peak-to-peak temporal change across windows exceeds 3σ and the quarter period `1 / (4 fmax)` |
| `uneven noise` | directional noise contrast ≥ 6 dB; static offsets are left `NaN` and only temporal `drift/jump` is checked |
| `unmeasurable` | no usable pairs, an offset beyond `max_offset_s`, or pairs that disagree with each other by more than the quarter period; the offset is left `NaN` |

## Method

When daily correlation files are present (`2_cc/data/days/*.h5`), `swant clock` runs three steps:

1. **Temporal shifts against an iteratively aligned reference correlation (RCF)** (Hable et al. 2018, Sec. 3.2–3.3 & 4.3, Figs. 9–10): starting from the highest-count window, each window is aligned to the RCF by waveform cross-correlation (SNR ≥ 1.0, `CC >= 0.85 * CC_av`, `CC²` weights with Huber IRLS) and re-stacked for up to 3 iterations. Because stationary uneven noise illumination affects each window and the RCF in the same way, it cancels out.
2. **Directional-noise check** (`swant.beam.bands_power`; Ruigrok et al. 2017): checks peak-to-median beam contrast on the surface-wave slowness ring (or median causal/acausal amplitude ratio for linear arrays). When contrast ≥ 6 dB (4× power), static offsets are suppressed (`NaN`, `uneven noise`).
3. **Causal–acausal time symmetry on the aligned stack** (Weemstra et al. 2021, Sec. 5–7; Naranjo et al. 2024, OCloC, Sec. 2.2–2.6): pairs at least 1.5 wavelengths apart with two-sided SNR ≥ 5 are first compared over a wide range of shifts in the lowest band, to find the right cycle, and then finely from the low to the high band. Station offsets follow by robust least squares (Huber 1964).

Without daily files (for example correlations imported from external files), only steps 2–3 run on `stack.h5` and `clocks.csv` reports one window (`all`). One-sided correlations are rejected because they carry no causal–acausal symmetry.

## Notes

- A common shift of the whole array cannot be seen here; offsets are relative to the array median.
- Shortest resolvable error duration: `window_days` (written to `bands.csv` and the log). Errors shorter than one window are averaged down in the window stack.
- Largest fixed offset: `max_offset_s` in `bands.csv` and the log. It is three periods of the lowest band (less when `cc.maxlag_s` is short). Where uneven noise hides the right cycle there, it is half a period of the band used, and a larger error may then appear as a smaller one.
- Noise from one side can also shift the two arrivals. When many stations are `unmeasurable`, check the fixed offsets of the others against station logs before using them; `drift/jump` is hardly affected.
- In symmetric stacking of equal-amplitude branches, a shift τ multiplies the waveform by `cos(2πfτ)`: below the quarter period `1 / (4f)` only the amplitude drops, while beyond it the phase flips sign. When the two branches have unequal amplitudes, even smaller shifts bias the phase velocity.
- Both Rayleigh (`ZZ`) and Love (`TT`) two-sided correlations are supported.

[Azimuths of horizontal channels](azimuths.md) · [Commands](../commands.md)
