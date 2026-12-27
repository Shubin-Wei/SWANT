# 2. Clean

[中文](clean.zh.md) | English

`swant clean` puts the records of all stations on one time grid for each day, removes the instrument response and lowers the sampling rate if asked. Gaps stay gaps.

```bash
swant clean -c yellowstone.yaml
```

The 92 stations and 92 days take about 3 minutes on 12 cores. The results are in `output/1_clean/`.

![Spectra of the cleaned records of several stations against time](../figures/tutorial/spectrogram.svg)

*Power spectral density (PSD) of ground velocity against time, in dB relative to 1 (m/s)²/Hz, for the stations with the lowest, the middle and the highest noise level. A row that ends early: the station has no more data.*

The horizontal bands between periods of about 3 and 20 s are the microseisms, which ocean waves produce. They are present on every day and are the strongest part of the signal of the next steps. Short vertical stripes are earthquakes; the correlation reduces their weight. A station whose row differs from all others has a fault: leave it out with `data.exclude_stations`.

![Spectra before and after cleaning](../figures/tutorial/spectra.svg)

*Spectra of one station before and after cleaning, each relative to its own median within the band: compare the shapes, not the levels.*

After cleaning, the spectrum no longer contains the instrument response and ends at 0.4 times the new sampling rate.

`output/1_clean/data/availability.csv` lists the hours of data of each station and day. When a station of the table was not used, `log.txt` gives the reason.

Method: [Manual](../manual/2_cleaning.md). Next: [Correlate](correlate.md).
