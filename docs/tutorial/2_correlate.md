# Correlate and stack

[中文](2_correlate.zh.md) | English

```bash
swant cc -c my.yaml
```

The records are cut into segments, whitened, correlated for every pair of stations and stacked. The stack brings out the surface waves that travel between the two stations. For Love waves the two horizontal channels are first turned across and along the path of each pair.

## Look for the surface waves

`figures/ccf_sections.png` shows the correlations of all pairs, sorted by distance, in several frequency bands. Up to 200 pairs are drawn as one line each; more are averaged in narrow distance bins and drawn as an image.

![Correlations against distance in four frequency bands](../figures/tutorial/ccf_sections.png)

Surface waves form a V: they arrive later at larger distance, at positive and negative lags, between the dashed lines of the velocity range. Here they are clear from 0.3 to 1 Hz, weaker from 1 to 2 Hz, and above 2 Hz seen only up to about 6 km.

| What you see | What to do |
|---|---|
| no V in a band | leave this band out later (`disp.fmin_hz`, `disp.fmax_hz`), or use more days |
| the V is cut off in a panel that ends at `cc.maxlag_s` | raise `cc.maxlag_s` and `cc.segment_s` |
| vertical stripes at all distances | look at `ccf_spectrum.png` for narrow lines and set `cc.notch_hz` to the values suggested in the log |

## Look at the direction of the noise

For an areal array `figures/noise_direction.png` shows where the noise comes from. The radius is the slowness, so surface waves form a ring.

![Beam power of the noise by direction and slowness](../figures/tutorial/beam_power.png)

A ring filled all round means noise from all sides, as here in (a) and (b). When only one side is filled, consider [the correction for noise from one side](../howto/noise_direction.md).

## Check the stability in time

`figures/ccf_time_*.png` shows a few pairs through time. The arrivals stay at the same lag when the clocks are right and the noise is steady. If they jump on some dates, look at the records of these days, or leave them out.

How the correlations are computed is described in [Methods 3](../methods/3_correlation.md). Next: [measure dispersion](3_dispersion.md).
