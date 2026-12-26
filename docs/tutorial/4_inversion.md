# 4. Invert for Vs

[中文](4_inversion.zh.md) | English

Set `inv.band_hz` to the range with smooth curves and many pairs from the step before, then run:

```bash
swant inv -c my.yaml
```

The travel times of all pairs and periods are inverted together for one 3-D model. The starting model, the grid and the depths are derived from the data. The line `end of the iterations` in the log says whether the inversion has converged; if all iterations were used, raise `inv.iterations`.

## Check the starting model

In `figures/start_model.png` the curve of the starting model (red) should pass through the measured averages (dots). Panel (b) shows how far the final model has moved from it.

![Average dispersion and starting model](../figures/tutorial/start_model.png)

If you have a model of your site, give it with `inv.start_model_file`.

## Check the fit

`figures/residuals.png` compares the travel-time residuals before and after the inversion. The final ones should be narrow and centred at zero.

![Travel-time residuals](../figures/tutorial/residuals.png)

`data/residuals.csv` lists them for each period. When one period fits much worse than its neighbours, go back to its measurements.

## Look at the model

`figures/slices.png` shows Vs at each depth. Every map has its own colour scale; read the numbers before you compare two depths.

![Vs at eight depths](../figures/tutorial/slices.png)

`figures/section_A.png` and `section_B.png` are vertical sections along the dashed lines of the maps.

![Vertical section of Vs](../figures/tutorial/section.png)

`figures/paths.png` shows the paths at some periods; the model is reliable where paths cross. The values are in `data/vs_model.csv`.

## Choose the smoothing

`inv.weight` controls how smooth the model is. The default is a good start. Before you interpret the strength of the anomalies, compare several values with [`swant lcurve`](../howto/smoothing_weight.md).

The inversion is described in [Methods 6](../methods/6_inversion.md). Next: [test the resolution](5_resolution.md).
