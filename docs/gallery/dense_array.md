# A small dense array

[中文](dense_array.zh.md) | English

A hundred stations 1.5 km apart image the upper two kilometres. The steps are those of the tutorial; frequencies are higher (0.2–8 Hz) and one or two days of records are enough.

![Vs at six depths below 100 stations](../figures/gallery/dense_array.svg)

*Vs at six depths below 100 stations. The basin, the fault zone and the fast body, which shows from 0.5 km down, are those of the [true model](../validation/synthetic.md#the-true-model). At 3 km, below all of them, weak traces remain: depth is resolved less sharply than position.*

## Commands

```bash
swant init  -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
swant lcurve -c my.yaml                # choose inv.weight, then run swant inv again
swant checker -c my.yaml --size 2.5
```

`--velocity` gives the slowest and fastest surface wave expected, in km/s. Soft ground near the surface needs a low first value. The example changes one of the suggested settings:

```yaml
inv:
  weight: 1.0        # the sharpest bend of the L-curve
```

It computes two days of records of 100 stations and takes 35 min with 14 cores (3.5 GB):

```bash
bash examples/workflows/areal/run.sh ../swant_areal 8
```

## Notes

- Waves up to about half the longest distance between stations can be measured. They sense the ground to a third to a half of their length.
- Where part of the array stands on rock and part on sediments, one reference curve does not suit both: [take it in parts](reference_curve.md#in-parts-of-an-array).
- Local sources such as roads and plants are close to such arrays. Look for them with [`swant sources`](noise_sources.md).

[Comparison with the true model](../validation/synthetic.md#areal-array) · [Manual](../manual/index.md)
