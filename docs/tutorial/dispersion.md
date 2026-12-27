# 4. Measure dispersion

[中文](dispersion.zh.md) | English

`swant disp` measures how fast the surface wave of each pair travels at each period: the phase velocity, that of a single crest, and the group velocity, that of the whole wave packet.

Set the band of the measurement in `yellowstone.yaml` first. For these stations it is 6.7 to 50 s: at shorter periods other waves are as strong as the direct surface wave, at longer periods few pairs are far enough apart.

```yaml
disp:
  fmin_hz: 0.02     # 50 s
  fmax_hz: 0.15     # 6.7 s
```

```bash
swant disp -c yellowstone.yaml
```

This takes 15 to 20 minutes on 12 cores and gives 95,000 phase velocities of 4018 pairs. The results are in `output/3_disp/`; `data/dispersion.csv` holds all velocities.

## Reference curve

The phase repeats with every cycle, so an approximate velocity is needed to know how many cycles have passed between two stations. SWANT reads it from the frequency–Bessel (F-J) spectrum of the whole array, which shows at which velocities the energy travels at each frequency.

![F-J spectrum with the reference curve](../figures/tutorial/fj_reference.svg)

*F-J spectrum of the array. Black: reference curve. Blue, dashed: the longest wavelength measured.*

The curve has to follow the fundamental mode, usually the lowest continuous ridge. This figure, `figures/fj_reference.png`, is drawn before the pairs are measured. If the curve leaves the ridge, stop the command, [correct the curve](../gallery/reference_curve.md) and start again.

## One pair

![Measurement of one pair](../figures/tutorial/pair.svg)

*Top: the correlation of one pair and the arrivals of the fastest and the slowest velocity expected. Bottom left: group velocity. Bottom right: phase velocity.*

The group velocity follows the ridge of the energy. The phase velocity follows one of several parallel curves, each a whole cycle apart; the reference curve tells which one. The image is drawn from the whole correlation, while the points are measured after other arrivals have been taken away, so they can lie a little beside its stripes.

## All pairs

![Dispersion curves of all pairs](../figures/tutorial/dispersion.svg)

*Left: phase velocity. Right: group velocity, which scatters more and is not used in the inversion of this tutorial. Grey: accepted curves, of 2000 pairs at most. Red: reference curve. Black: median of the pairs at each period; the bars show one standard deviation between pairs.*

The curves should be smooth and form one bundle around the reference. The width of the bundle shows how much the velocities vary across the region. A second bundle, parallel to the first, means wrong cycle counts: check the reference curve there.

If few values were accepted, `log.txt` counts the [reasons](../files.md#why-a-value-was-rejected).

Method: [Manual](../manual/5_dispersion.md). Next: [Invert for Vs](inversion.md).
