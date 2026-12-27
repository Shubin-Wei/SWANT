# 5. Invert for Vs

[中文](inversion.zh.md) | English

`swant inv` inverts the travel times of all pairs and periods together for Vs on a three-dimensional grid. It uses the phase velocities at a few periods spread over the band, here 19,640 travel times at 7 periods, because neighbouring periods carry nearly the same information.

The smoothing weight sets how much neighbouring nodes may differ. With the default of 0.15 this model has patches narrower than the distance between stations, so set in `yellowstone.yaml`:

```yaml
inv:
  weight: 0.5
```

```bash
swant inv -c yellowstone.yaml
```

This takes about 3 minutes on 12 cores. The results are in `output/4_inv/`; the model is in `data/vs_model.csv`. Grid, depths and starting model follow from the measured velocities. The last lines of `log.txt` should say that the iterations have converged.

## Starting model

![Starting model, final models and their median](../figures/tutorial/vs_model_1d.svg)

*Grey dashed: starting model. Coloured: the final model below each place, coloured by its distance from the median. Black: median of the final model.*

The starting model is the one-dimensional model that fits the average dispersion curve. It should change smoothly with depth. If it swings up and down, the average curve is not smooth: look for the period at fault in `data/start_fit.csv`, often the longest with the fewest pairs, and leave it out with `inv.band_hz`. The spread of the coloured lines shows at which depths the region varies most.

## Fit

![Travel-time residuals before and after the inversion](../figures/tutorial/residuals.svg)

*Measured minus predicted travel times, before (grey) and after (red) the inversion.*

After the inversion the residuals should be centred at zero and spread less.

## Maps

![Vs at six depths](../figures/tutorial/slices.svg)

*Vs at six depths. Red is slow, blue is fast. Each map has its own colour scale.*

Neighbouring depths look alike, because each period senses a range of depths. Slow areas near the surface are usually sedimentary basins, here those of Wyoming in the south-east. The slow area near 44.4° N, 110.5° W lies below the Yellowstone caldera; from 40 km down it extends south-west below the Snake River Plain. A published model shows the same ([comparison](../validation/published.md)).

## Sections

![Two vertical sections of Vs with the ground above them](../figures/tutorial/sections.svg)

*Vs along the two lines on the map, with the ground and the nearest stations above.*

## Paths

![Paths of the measurements at several periods](../figures/tutorial/paths.svg)

*Paths between the stations at several periods, at most 2000 for each.*

![Coverage of the sections by the paths](../figures/tutorial/coverage.svg)

*Coverage of the two sections by the data: how much the measured travel times depend on Vs at each place. Deeper nodes stand for thicker layers, hence the steps.*

The model rests on data where many paths cross. Elsewhere its values come from the smoothing.

How to choose the weight for other data: [Smoothing weight](../gallery/smoothing_weight.md). Method: [Manual](../manual/6_inversion.md). Next: [Check the model](checks.md).
