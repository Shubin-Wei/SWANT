# Open records of a regional network

[中文](regional.zh.md) | English

Measured data, from the download to a model of the crust: 20 broadband stations 40–70 km apart around the Uinta Mountains (Utah, Wyoming and Colorado, USA). The phase velocities are compared with published ones.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| vertical records at 1 Hz (LHZ), December 2007 and January 2008, 0.15 GB to download | 3.5 min after the download (2 min) | 0.5 GB | 0.7 GB |

The records are those of the USArray Transportable Array (network TA, [doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)), open at the EarthScope data centre. The published phase velocities are the maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)), from the noise recorded by the same network, but by another method and with many more stations. Cite both if you use them. The repository holds the commands and the figures, not the data.

## Run it

It needs the internet:

```bash
bash examples/workflows/regional/run.sh /path/to/regional 8
```

The download is one command; with `--list` it only shows the stations and the size:

```bash
swant download -o ta --start 2007-12-01 --end 2008-01-31 \
    --network TA --region -112 -108 39.4 41.6 --channel LHZ
```

Two settings differ from those of `swant init` (`examples/workflows/regional/settings.yaml`):

- `disp.fj_band_hz: [0.024, 0.15]`. Above 0.15 Hz the F-J spectrum has no ridge at this station spacing. In a first run without it, `swant disp` warned that the reference disagrees with the group velocities.
- `inv.weight: 0.5`. `swant lcurve` finds no corner between 0.05 and 5. With the default 0.15 the model has patches smaller than the station spacing.

## What you should see

![Phase velocities against the published maps](../../examples/workflows/regional/figures/comparison.png)

*(a) Phase velocities of all pairs, their median, and the median of USANT15 over the area. (b) SWANT minus USANT15, median and spread: pair by pair, with USANT15 averaged along the path, and pixel by pixel on the maps of `swant maps`. (c–f) The maps at 10 and 20 s.*

![Vs model and checkerboard](../../examples/workflows/regional/figures/model.png)

*(a–c) Vs at three depths, in percent of the median. (d–f) The recovered 100 km checkerboard; lines: cells of the input.*

- The two sets of phase velocities agree to 0.5 % in the median from 10 to 25 s, and to 1.0 % at 8 s. SWANT is a little slower at every period.
- The spread of the differences between pairs is 1.1–1.7 %. The maps of both show the same structures at 8–15 s (correlation 0.79–0.91), less well at 20 and 25 s (0.7), where the velocity varies by only 1 %.
- The geology fits: slow in the Uinta Basin (40.3° N, 110° W) and in the basins of southern Wyoming, fast between them below the eastern Uinta Mountains.
- The 100 km cells come back with r 0.96 down to 10 km and 0.76 at 40 km; the share of the amplitude falls from 0.8 to 0.4.

## What not to trust

- Structures smaller than about 100 km, and everything outside the stations.
- Amplitudes below about 20 km, less than 0.7 of which are recovered, and the depth of the Moho: phase velocities at these periods do not fix a sharp boundary.
- The agreement as an independent proof. Both use the noise recorded by one network and could share its bias. The weight was set with the comparison known; the phase velocities of the pairs do not depend on it.

**See also**: [Download records](../howto/download.md) · [tutorial](../tutorial.md) · [Map phase and group velocities](../howto/velocity_maps.md)
