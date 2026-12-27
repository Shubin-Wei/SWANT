# Noise sources near the array

[中文](noise_sources.zh.md) | English

A plant, a road or a waterfall near the array adds arrivals before the direct wave. `swant sources` finds such sources in the stacked correlations, gives their positions and lists the paths they disturb. It comes after `swant disp`, for Rayleigh waves and areal arrays.

![Map of how well a source at each point explains the correlations](../figures/gallery/noise_sources.svg)

*How well a source at each point explains the correlations, relative to the best point; blank below −6 dB. Star: the source found, 0.27 km from its true place; the wavelength is 3.5 km. The line around the star shows how well the position is known.*

## Commands

```bash
swant sources -c my.yaml               # after swant disp; nothing to set
```

The results are in `output/5_sources/data/`: `sources.csv` with the positions, and `affected_paths.csv` with the pairs on which the wave of a source comes before the direct one.

When a source is active during part of the time only, leave this time out in a copy of the configuration:

```yaml
output_dir: output_dates
data:
  start_date: 2024-05-01
  end_date: 2024-05-20
```

The cleaned records can be used again; correlate and measure anew:

```bash
mkdir -p output_dates
cp -r output/1_clean output_dates/     # or a link: ln -s ../output/1_clean output_dates/
swant cc   -c dates.yaml
swant disp -c dates.yaml
```

The example adds a source inside the array to the records of the [two-minute example](../installation.md#a-two-minute-example), with 20 % of their energy (3 min with 8 cores):

```bash
bash examples/methods/noise_sources/run.sh ../swant_quick ../swant_sources 8
```

## Notes

- This source raises the median error of the phase velocities from 0.59 to 1.29 %. Use a time without the source, or leave out the frequencies at which it is found (`inv.band_hz`).
- A source that gives about 10 % or more of the energy recorded inside the array is usually found, one beside the array less often.
- `affected_paths.csv` says by how much the wave of the source precedes the direct one on each path (`lead_s`), not how strong it is there. A source inside the array precedes the direct wave on most paths; how much of the correlations it explains is `b` in `sources.csv` (0–1).
- A star can also be a strong scatterer.
- Stations along a line cannot tell one side from the other; the command refuses them.
- For distant noise that comes mostly from one side, see [Uneven noise](noise_direction.md).

[Manual](../manual/3_correlation.md)
