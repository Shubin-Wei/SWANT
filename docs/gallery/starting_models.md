# Starting models

[中文](starting_models.zh.md) | English

The inversion improves a starting model until the travel times fit. Where the data say little, the result stays near the start. `swant starts` inverts the same data from three other starting models.

![Starting models and final models](../figures/gallery/starting_models.svg)

*Left: the four starting models. Right: the mean velocity of each final model against depth, in the same colours. Where the lines lie together, the data decide.*

## Commands

```bash
swant starts -c my.yaml                  # after swant inv
swant starts -c my.yaml --change 20      # 20 % faster and slower instead of 10 %
```

It takes about as long as three inversions. The three other models are 10 % faster, 10 % slower, and a straight line from the surface velocity to that of the half-space. The numbers, also the standard deviation of the four models before and after the inversion, are in `5_starts/data/starts.csv`, the misfits in `fits.csv`.

## If you suspect a low-velocity layer

The default 1-D starting model is smoothed over depth so errors in the average dispersion curve do not produce oscillations. That smoothing weakens a thin low-velocity layer, and the 3-D inversion mostly retains that contrast while fitting the travel times equally well. To test a low-velocity layer from independent information (boreholes, geology, or active-source data):

1. Run `swant inv -c my.yaml` once. The starting model is in `4_inv/data/start_model.csv` (`depth_km,vs_kms`). Copy the folder `4_inv` to another place: the next run overwrites it.
2. Copy `start_model.csv` (for example to `lowv_start.csv`), lower Vs in the suspected depth interval, set `inv.start_model_file: lowv_start.csv` in `my.yaml`, and re-run `swant inv -c my.yaml`.
3. Compare the misfits of the two runs, `4_inv/data/residuals.csv`. Then run `swant starts -c my.yaml`: its straight-line starting model has no low-velocity layer. In `5_starts/data/starts.csv`, see whether the final model from it approaches the others at that depth, and in `fits.csv` whether it fits as well. If the misfits are alike and the models stay apart, the dispersion data alone do not tell whether the layer is there.

## Notes

- The velocity of the half-space is not inverted, so the lines part near the bottom of the model.
- A final model that fits clearly worse than the others has not converged; compare the others.
- The values are for a whole depth and do not say which part of a map is better.
- The test is used by Fang et al. (2015) and Xie et al. (2021), and recommended by Foti et al. (2018) ([references](../references.md)).

[Manual](../manual/6_inversion.md) · [Options](../commands.md#swant-starts)
