# Regional networks

[中文](regional.zh.md) | English

With stations tens of kilometres apart the waves have periods of seconds to tens of seconds and sense the crust. This page goes from the download of open records to a model: 20 broadband stations 40–70 km apart around the Uinta Mountains (Utah, Wyoming and Colorado, USA).

## What is particular

- Records at 1 Hz are enough, and weeks to months are needed.
- Instruments differ between networks, so the response has to be removed (`--response`).
- Without `--velocity`, `swant init` takes 2.5–4.5 km/s when the longest pair exceeds 100 km.
- The F-J spectrum has a ridge only at wavelengths longer than about the station spacing. The band of the reference usually has to be limited.
- There are published maps to compare with, so [maps of velocity](velocity_maps.md) are worth making.

## Settings

| Setting | Value | Reason |
|---|---|---|
| `disp.fj_band_hz` | `[0.024, 0.15]` | above 0.15 Hz the F-J spectrum has no ridge at this spacing. In a first run without it, `swant disp` warned that the reference disagrees with the group velocities |
| `inv.weight` | 0.5 | `swant lcurve` finds no corner between 0.05 and 5; with the default 0.15 the model has patches smaller than the station spacing |

## Run the example

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| vertical records at 1 Hz (LHZ), December 2007 and January 2008, 0.15 GB to download | 3.5 min after the download (2 min) | 0.5 GB | 0.7 GB |

It needs the internet:

```bash
bash examples/workflows/regional/run.sh ../swant_regional 8
```

The download is one command. With `--list` it only shows the stations and the size ([Download records](download.md)):

```bash
swant download -o ta --start 2007-12-01 --end 2008-01-31 \
    --network TA --region -112 -108 39.4 41.6 --channel LHZ
```

The records are those of the USArray Transportable Array (network TA, [doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)), open at the EarthScope data centre. Cite them if you use them. The repository holds the commands and the figures, not the data.

## Read the result

![Vs model and checkerboard](../../examples/workflows/regional/figures/model.png)

*(a–c) Vs at three depths, in percent of the median. (d–f) The recovered 100 km checkerboard; lines: cells of the input.*

The model is slow in the Uinta Basin (40.3° N, 110° W) and in the basins of southern Wyoming, and fast between them below the eastern Uinta Mountains. The checkerboard returns down to 40 km, with 0.8 of its amplitude at the surface and 0.4 at 40 km. Interpret structures of 100 km and more within the network.

## Compared with published velocities

The maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)) come from the noise recorded by the same network, but by another method and with many more stations.

![Phase velocities against the published maps](../../examples/workflows/regional/figures/comparison.png)

*(a) Phase velocities of all pairs, their median, and the median of USANT15 over the area. (b) SWANT minus USANT15, median and spread, pair by pair and pixel by pixel.*

![Maps of USANT15 and SWANT and their difference](../../examples/workflows/regional/figures/comparison_maps.png)

*USANT15, SWANT and their difference at 10 s (a–c) and 20 s (d–f).*

Pair by pair the phase velocities are lower than the published ones by 0.3 to 0.4 % in the median from 10 to 25 s, and by 1.0 % at 8 s. Both sets of maps show the same structures at 8–15 s (correlation 0.79–0.91). The other periods are in [Results compared](../comparison/published.md#western-united-states-phase-velocities).

## See also

- [Rayleigh waves: 3-D Vs](rayleigh.md), [Maps of phase and group velocity](velocity_maps.md)
- [Download records](download.md)
