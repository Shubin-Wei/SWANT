# 5. From dispersion to Vs

[中文](5_dispersion_to_vs.zh.md) | English

After this page you know how velocities at many frequencies become a model of the ground, why many models fit the same data, and what the inversion adds to choose one of them.

## Forward and inverse

Given the Vs, Vp and density of a stack of layers, theory gives the dispersion curve exactly. This is the **forward** calculation. We need the opposite: the curve is measured, the ground is wanted. No formula leads back. The **inversion** therefore works by trial and correction:

1. start with a model;
2. compute its dispersion, and compare it with the measured one;
3. use the depth sensitivity ([page 2](2_surface_waves.md)) to see which depths must change to reduce the difference;
4. change the model, and repeat until the difference is about as large as the errors of the data.

## Many models, one curve

Each velocity is an average over a range of depths, and the ranges of different frequencies overlap. If one layer is made slower and the layers around it faster, the averages stay nearly the same. A dispersion curve with errors of 1 % cannot tell such models apart. The inversion is **non-unique**.

![Many models that fit one curve](figures/5_many_models.png)

*(a) A curve with random errors of 1 % (bars: two standard errors), and the curves of 67 models. (b) The models: inversions from random starts with nodes at random depths, all with a misfit of less than 1.2 %. Black: the true ground. Script: `docs/scripts/basics_5_inversion.py`.*

What the models have in common can be believed, what differs cannot:

- the general increase with depth is the same in all of them;
- a thin layer can have almost any velocity. A layer that is thin compared with the wavelengths that reach it hardly changes the average, so a single spike in a model means little;
- the uncertainty grows with depth. Below about half of the longest wavelength there is almost no information, and the model there is whatever the method puts in.

The same holds at the very top: above a third to a half of the *shortest* wavelength only the average is known.

## Choosing one model

To obtain one model, the inversion needs a rule beyond the data. The usual rule is: **among the models that fit, take the smoothest**, or the one closest to the starting model (Constable et al. 1987). Structure then appears only where the data ask for it. This is called *regularization*. How strongly the rule counts against the fit is set by a weight.

![Three weights of the smoothing](figures/5_smoothing.png)

*Inversion of the same curve with three smoothing weights, 23 nodes. Same script.*

- **Too little (a).** The misfit is smallest, but the model swings wildly: it fits the errors of the data.
- **In between (b).** The misfit is as large as the errors of the data, 1 %, and the model is close to the truth.
- **Too much (c).** The model is smooth, and it does not explain the data.

A small misfit is therefore no proof of a good model. The misfit should be about as large as the errors, not smaller. When the errors are not well known, one computes models for several weights, plots the misfit against the roughness, and takes the weight at the bend of the curve, the *L-curve* (Hansen 1992).

Smoothing has a price. Sharp boundaries become gradual, and anomalies become weaker than they are in the ground. The model is a blurred picture, and the next page is about how blurred it is.

## From one curve to a 3-D model

An array gives a curve for every pair of stations, an average *along the path* as well. There are two ways to a 3-D model:

- **Two steps.** For each frequency, combine all paths into a map of the velocity; then invert the curve at each point of the maps for Vs with depth.
- **Direct.** Invert all travel times of all pairs and frequencies at once for Vs on a 3-D grid (Fang et al. 2015). The smoothing then acts on the model itself, in all directions, and rays are traced again as the model changes. SWANT does this.

What has been said about non-uniqueness holds for both.

## Try it

Two grounds, one of them with a slow layer 300 m thick at 1.4 km depth:

```python
import numpy as np
from swant import api

f = np.array([0.4, 0.6, 0.8, 1, 1.5, 2, 3, 5])  # Hz
smooth_depth = [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5]  # km
smooth_vs = [0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2]  # km/s
# the other ground has a slow layer from 1.4 to 1.7 km (two nodes 1 m apart make a boundary)
layer_depth = [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.4, 1.401, 1.7, 1.701, 2.2, 3, 4, 5]
layer_vs = [0.6, 0.75, 0.9, 1.04, 1.29, 1.56, 1.87, 2.4, 1.48, 1.62, 2.8, 3.18, 3.01, 2.61, 2.69]

a = api.phase_velocity(smooth_depth, smooth_vs, 1 / f)
b = api.phase_velocity(layer_depth, layer_vs, 1 / f)
print("frequency (Hz)  ", f)
print("smooth ground   ", a.round(3))
print("with slow layer ", b.round(3))
print("difference (%)  ", (100 * (b / a - 1)).round(1))
at = 1.55  # km, in the middle of the layer
print("Vs at %.2f km: %.2f and %.2f km/s" % (at, *(np.interp(at, *m) for m in (
    (smooth_depth, smooth_vs), (layer_depth, layer_vs)))))
```

```text
frequency (Hz)   [0.4 0.6 0.8 1.  1.5 2.  3.  5. ]
smooth ground    [1.984 1.567 1.286 1.112 0.889 0.79  0.705 0.646]
with slow layer  [1.983 1.553 1.292 1.106 0.885 0.789 0.704 0.646]
difference (%)   [-0.  -0.9  0.5 -0.6 -0.5 -0.2 -0.  -0. ]
Vs at 1.55 km: 2.23 and 1.55 km/s
```

Vs in the layer differs by 30 %, the curves by less than 1 %. Measurements with errors of 1 % cannot decide between the two. Other information can: a borehole, the geology, Love waves or higher modes.

## In SWANT

- What is minimised, the starting model, the grid and the stopping rule: [Methods 6](../methods/6_inversion.md)
- Running it and reading the residuals: [Tutorial 4](../tutorial/4_inversion.md)
- Vp, density and other assumptions: [Limits](../methods/8_limits.md#vpvs-and-density)
- Next: [6. Resolution](6_resolution.md)

## Literature

- Fang et al. (2015), direct inversion for 3-D Vs: [doi:10.1093/gji/ggv080](https://doi.org/10.1093/gji/ggv080)
- Constable et al. (1987), the smoothest model that fits: [doi:10.1190/1.1442303](https://doi.org/10.1190/1.1442303)
- Hansen (1992), the L-curve: [doi:10.1137/1034115](https://doi.org/10.1137/1034115)
- Maraschini & Foti (2010), many models from one data set: [doi:10.1111/j.1365-246X.2010.04703.x](https://doi.org/10.1111/j.1365-246X.2010.04703.x)
- Jackson (1972), what can be learned from data that are inaccurate and insufficient: [doi:10.1111/j.1365-246X.1972.tb06115.x](https://doi.org/10.1111/j.1365-246X.1972.tb06115.x)

Full entries: [References](../references.md).
