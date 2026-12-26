# Measure dispersion

[中文](3_dispersion.zh.md) | English

```bash
swant disp -c my.yaml
```

Surface waves of low frequency reach deeper and usually travel faster. This step measures the phase velocity and the group velocity of every pair at each frequency.

## Check the reference curve

The phase of a wave repeats every cycle, so a reference curve is needed to choose the right one. SWANT picks it on the frequency–Bessel (F-J) spectrum of the whole array. In `figures/fj_reference.png` the black line has to follow the ridge of the fundamental mode, usually the lowest continuous ridge.

![F-J spectrum with the reference curve](../figures/tutorial/fj_reference.png)

When it does not, there are two settings:

![Guide points and the limit of the band on an F-J spectrum](../figures/fj_guide.png)

- **The line is on another ridge** (a). Give one or more points `[frequency, velocity]` on the right ridge:

  ```yaml
  disp:
    fj_points: [[0.45, 2.6], [2.0, 1.4]]
  ```

  Where a higher mode is stronger over a long stretch, give a point on both sides of that stretch.

- **The ridge ends inside the band** (b). Limit the band of the reference:

  ```yaml
  disp:
    fj_band_hz: [0.3, 2.0]
  ```

If there is no usable ridge at all, [give a model or a curve](../howto/reference.md). `figures/reference_check.png` compares the reference with the measured group velocities; the log warns where they disagree.

## Look at the curves

`figures/phase_curves.png` and `group_curves.png` show the accepted curves of all pairs, their median and the number of pairs at each frequency.

![Phase velocities of all pairs](../figures/tutorial/phase_curves.png)

Good curves are smooth and lie in one bundle around the reference; the bundle is wider where the ground varies more. A second bundle above or below the first is a sign of a wrong cycle count: check the reference there. Note the frequency range with many pairs, which you will need for the inversion.

## Look at single pairs

`figures/pair_*.png` shows how a few pairs were measured: the waveform, the group velocity on the ridge of the energy, and the phase velocity on one of the crests.

![Measurement of one pair](../figures/tutorial/pair.png)

## When many values are rejected

`figures/rejections.png` shows why values were rejected at each frequency.

| Reason | What to do |
|---|---|
| `path_short` | nothing: the pair is too close for this wavelength |
| `snr`, `no_arrival` | use more days, or narrow the band to where `ccf_sections.png` shows waves |
| `no_reference` | extend the reference curve to these frequencies |
| `cycle_ambiguous`, `phase_slip`, `tomographic_residual` | check the reference curve |
| `jackknife` | the value changes with time: look at `ccf_time_*.png` |

All reasons are listed in [Files](../files.md#why-a-value-was-rejected).

The measurement is described in [Methods 4](../methods/4_reference.md) and [Methods 5](../methods/5_dispersion.md). Next: invert for Vs ([Rayleigh waves](rayleigh.md#5-invert-for-vs)) or Vsh ([Love waves](love.md#5-start-from-the-rayleigh-model)), or [map the velocities](velocity_maps.md#3-make-the-maps) without going to depth.
