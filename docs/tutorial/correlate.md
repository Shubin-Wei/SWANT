# 3. Correlate

[中文](correlate.zh.md) | English

`swant cc` correlates the simultaneous noise of every pair of stations and stacks the days. The result is the surface wave that one station would record if the other were a source.

```bash
swant cc -c yellowstone.yaml
```

The 92 stations form 4186 pairs, which take about 3 minutes on 12 cores. The results are in `output/2_cc/`.

![Correlations against distance, drawn as waveforms](../figures/tutorial/ccf_waveforms.svg)

*Correlations sorted by the distance between the stations: one pair for every 20 km, each scaled to its own maximum, positive amplitudes black. The two coloured lines mark constant velocities.*

The surface waves form a V: the farther apart the stations, the later the waves arrive, at positive and at negative lags. One side can be stronger: more noise travels that way. They should lie between the two lines; if they do not, widen `data.velocity_range_kms` and run the step again. If there is no V in either figure, more days or another band of frequencies are needed; continue only when it is there.

![The same correlations drawn as an image](../figures/tutorial/ccf_image.svg)

*The same correlations as an image, averaged in narrow bins of distance.*

The average suppresses the noise of single pairs, so weak waves show here first. With a dense array look at this figure before the waveforms.

When `log.txt` lists narrow spectral lines, frequencies at which machines run, copy them into `cc.notch_hz` and run the step again ([more](../troubleshooting.md#narrow-spectral-lines)).

## Direction of the noise

![Energy of the noise against direction and slowness](../figures/tutorial/noise_direction.svg)

*Energy of the noise by the direction it comes from and by slowness (the reciprocal of velocity), relative to the strongest point of each band.*

Surface waves form a ring, because they come from many directions at nearly the same velocity. The brighter a part of the ring, the more noise comes from there. A ring that is complete, though uneven, is what the measurement needs. At 2.5–5 s there is no ring: stations 50–70 km apart are too far from each other for surface waves this short. The measurement therefore starts at longer periods. If almost all energy comes from one side, use the [correction for uneven noise](../gallery/noise_direction.md).

## Stability in time

![Daily correlations of one pair](../figures/tutorial/ccf_time.svg)

*Correlations of one pair on each day; at the top the stack of all days.*

The waves arrive at the same lag every day. If they jump on some dates, the clock of a station was wrong; leave these dates or the station out.

Method: [Manual](../manual/3_correlation.md). Next: [Measure dispersion](dispersion.md).
