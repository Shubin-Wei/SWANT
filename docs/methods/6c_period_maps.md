# 6c. Phase and group velocity maps (`swant maps`)

[中文](6c_period_maps.zh.md) | English

**What it does.** For every period and each kind of velocity, the travel times of all pairs are inverted for one map of that velocity, without depth. How to run it, how to read the figures and what not to interpret: [Map phase and group velocities](../tutorial/velocity_maps.md).

## Method

This is the usual surface-wave tomography of single periods (Barmin et al. 2001; Lin et al. 2008). For one period the map v minimizes

```math
\min\ \frac{1}{S_W}\left\|W\,\frac{t_{\mathrm{obs}}-t(v)}{t_{\mathrm{obs}}}\right\|^2 + \frac{w^2}{n}\left\|D\,u\right\|^2 + \frac{d^2}{n}\left\|u\right\|^2,\qquad u=\frac{v-v_0}{v_0}
```

with the Huber weights W, S_W the sum of their squares, w = `inv.weight`, d = `inv.damping`, n the number of nodes, and D the first differences between neighbouring nodes scaled to a third of the median wavelength of that period. The reference and starting value v₀ is the median velocity of the pairs. It is the inversion of `swant inv` for a model of one layer whose velocity is the map itself, and the same code computes it.

Two choices differ between programs:

- **Rays.** They are traced again in the present map by fast marching, as in the 3-D inversion. Barmin et al. (2001) and Lin et al. (2008) keep them on great circles, which is enough where velocities vary by a few percent, but not in and around slow basins.
- **Smoothing.** Its strength is often taken from the corner of an L-curve (Roux et al. 2016; Zigone et al. 2019; Magrini et al. 2022). Here it is `inv.weight`, one weight for all periods.
The values written are those of the cubic B-spline at the nodes, whose coefficients are the unknowns.

## Resolution

`resolution_km` is the horizontal resolution of Lin et al. (2008) after Levshin et al. (2005): two standard deviations of the Gaussian that fits a row of the resolution matrix (Barmin et al. 2001, their equation 34), at least the grid spacing. It is the quantity `swant resolution` gives for the 3-D model ([section 7](7_resolution.md)). `centre_offset_km` is the distance from the node to the centre of the same row: where it is not small against the resolution, the value belongs to a place beside the node. `dws` is the sum of the derivatives of the travel times with respect to the node. Where it is far below its usual value on the map, or 0, hardly any ray passes and the value comes from the surroundings. `resolution_km` is empty (nan) where the data do not resolve the node at all; the figures show the nearest value there.

