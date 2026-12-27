# A line of stations

[中文](line.zh.md) | English

Stations along a line give one vertical section below them. The steps are those of the tutorial, with `--array line` in the configuration.

![Vertical section of Vs below a line of stations](../figures/gallery/line.svg)

*Vs below 81 stations 0.2 km apart. The slow basin and the slow fault zone lie where the [true section](../validation/synthetic.md#line) has them. The fast body in the north lies at 0.6–1.6 km in truth and comes out too deep.*

## Commands

```bash
swant init  -o my.yaml --raw raw --stations stations.txt --out output --array line
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
swant checker -c my.yaml --size 2.5
```

The example changes three of the suggested settings:

```yaml
disp:
  snr_min: 5         # each pair has the reference curve of its own part of the line
inv:
  grid_km: 0.4       # twice the station spacing
  weight: 0.2        # the corner of the L-curve
```

It computes two days of records of 81 stations and takes 30 min with 14 cores (2.5 GB):

```bash
bash examples/workflows/line/run.sh ../swant_line 8
```

## Notes

- The reference curve changes along the line: each pair has that of its own part (`disp.fj_window_wavelengths`). `fj_reference.png` shows the spectrum of the whole line and the median of these curves, which need not follow its ridge exactly.
- All paths follow the line, so a structure beside it is drawn into the section.
- The direction of the noise cannot be found from a line. The [correction for uneven noise](noise_direction.md) and the [search for noise sources](noise_sources.md) need an areal array.
- Only few pairs are long, so the deep part of the section rests on little data. The [checkerboard](checkerboard.md) of a line reverses along the line and with depth, so it tests both.

[Comparison with the true section](../validation/synthetic.md#line) · [Manual](../manual/4_array_spectrum.md)
