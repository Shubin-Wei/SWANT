# 1. Download

[中文](download.zh.md) | English

The tutorial images the crust around Yellowstone with three months of open records from the USArray Transportable Array (network TA, [doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)): 92 stations about 60–70 km apart, one sample per second.

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ
```

This fetches 1 GB in about ten minutes. Add `--list` to see the stations and the size first. The folder `ta` then holds the records, the instrument responses and the station table. If the download is interrupted, repeat the command: it asks only for what is missing.

Write the configuration file:

```bash
swant init -o yellowstone.yaml --raw ta/waveforms --stations ta/stations.csv \
    --response ta/responses --out output
```

![Stations of the tutorial on a relief map](../figures/tutorial/stations.svg)

*The 92 stations. They cover an area of about 810 × 650 km, so the longest pairs are 930 km apart.*

The longest pair sets the longest usable period and with it the depth: a pair should be at least two wavelengths apart, and a wave senses the ground to a third to a half of its wavelength. The distance between neighbouring stations sets the size of the structures that can be told apart.

The whole tutorial needs about 10 GB of disk space. With your own records, begin at [Preparing data](../prepare.md). All options of the download are in [Commands](../commands.md#swant-download).
