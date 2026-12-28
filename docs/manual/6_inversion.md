# 6. Inversion for Vs

[中文](6_inversion.zh.md) | English

The measurements are travel times between pairs of stations, one for each frequency. The inversion looks for the ground that explains them all. SWANT offers three forms:

| Command | Unknown | Use |
|---|---|---|
| `swant maps` | c or U on a map, one map per period | a first look at the data, without any assumption on depth |
| `swant inv` | Vs in three dimensions | the main result |
| `swant joint` | Vsv and Vsh/Vsv in three dimensions | Rayleigh and Love waves together |

`swant inv` goes directly from the travel times to Vs, without maps in between ([Fang et al. 2015](https://doi.org/10.1093/gji/ggv080)). Rays bend towards fast regions, and in a direct inversion they are traced anew after every change of the model.

## Many models fit

![Many velocity profiles that fit one dispersion curve](../figures/manual/foti2018_fig33.png)

*(a) Shear velocity profiles that all fit the same data within its errors; red: smallest misfit; green dashed: limits of the search. (b) Their dispersion curves (lines) and the data (red bars). (c) Data and curve of the best profile. Figure 33 of [Foti et al. (2018)](https://doi.org/10.1007/s10518-017-0206-7), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

The profiles differ, above all at depth, yet their curves can hardly be told apart. Every frequency averages over a range of depths, so details smaller than this range leave no trace in the data. An inversion has to say which of the many models it prefers. The usual preference is a *smooth* model: it shows only the structure that the data require.

## How smooth?

![Smoothing: too little, in between, too much](../figures/manual/smoothing.svg)

*Synthetic dispersion curve, 0.4–5 Hz, with errors of 1 %. (a–c) True (black) and inverted (red) Vs for three weights of the smoothing. (d) Roughness of the model against the misfit; numbers: weights, red the one of (b).*

With too little smoothing (a) the model follows the errors of the data and oscillates. With too much (c) it no longer fits. In between (b) it recovers the true profile. Panel (d) is the *L-curve* ([Hansen 1992](https://doi.org/10.1137/1034115)). At large weights a smaller weight improves the fit a lot. At small weights it only makes the model rougher. The corner is a good choice, and here it fits the data to 1 %, which is their error. `swant lcurve` draws this curve for your data, with the weight in use in red.

## Forward calculation

The *forward calculation* predicts the travel times of a given model, in two stages.

**From Vs to velocity maps.** Below every point of the map, the ground is a stack of layers. Vp and density follow from Vs by the relations of [Brocher (2005)](https://doi.org/10.1785/0120050077). The phase and group velocities of the stack come from the program of [Herrmann (2013)](https://doi.org/10.1785/0220110096) that DSurfTomo uses. The same calculation gives the kernels ∂c/∂Vs of [page 1](1_noise_and_surface_waves.md#how-deep-a-wave-sees).

**From velocity maps to travel times.** In the map of one period, the travel time along the fastest path is

```math
t_{AB} = \int_{\text{path}} \frac{\mathrm{d}s}{c(\mathbf{x})}
```

The path is found by the *fast-marching method*, which follows the wave front through the map ([Rawlinson & Sambridge 2005](https://doi.org/10.1071/EG05341)).

### Rays and waves

A ray is a line without width. A wave of wavelength λ feels a zone around it, about √(λ × distance) wide.

![What a wave feels beside the ray](../figures/manual/rays_and_waves.svg)

*(a) Effect of a slow spot on the phase travel time between two stations 8 wavelengths apart, against the position of the spot. Red: the wave arrives later. (b) Delay by a slow disc halfway along the path, as a percentage of the delay of the ray through its centre.*

A slow body half a wavelength wide delays the wave by only a fifth of what a ray predicts, because the wave bends around it. From about two wavelengths on, the two agree. An inversion with rays shows small bodies too weak.

With `inv.travel_times: waves` the travel times come from the wave equation on the map of each period ([Wielandt 1993](https://doi.org/10.1111/j.1365-246X.1993.tb02527.x); [Tape et al. 2007](https://doi.org/10.1111/j.1365-246X.2006.03191.x)):

```math
\nabla^2 G + \frac{\omega^2}{c^2(\mathbf{x})}\,G = -\delta(\mathbf{x}-\mathbf{x}_A)
```

G is the field of a source at station A, and its phase at station B gives the travel time. The fields of A and B together give the derivative with respect to the map, which for a uniform map is the pattern in (a):

```math
\frac{\partial \ln G_{AB}}{\partial c(\mathbf{x})} = -\frac{2\omega^2}{c^3}\,\frac{G_A(\mathbf{x})\,G_B(\mathbf{x})}{G_{AB}}
```

This option takes more time and memory. It is worth it when the targets are one to two wavelengths wide.

## Grid and data

The unknowns are the values of Vs at the nodes of a grid. The program derives the grid from the wavelengths in the data:

| Choice | Rule | Reason |
|---|---|---|
| Horizontal spacing `inv.grid_km` | a third of the median wavelength | surface waves resolve about one wavelength |
| First depth step | a quarter of the shortest wavelength | nothing thinner is seen |
| Deeper steps | a quarter of the depth | the resolution falls with depth |
| Deepest node | half of the longest wavelength | usual estimate of the depth reached ([Foti et al. 2018](https://doi.org/10.1007/s10518-017-0206-7)) |
| Periods | about seven per factor of ten in frequency | neighbouring frequencies share the same filter and add little |

All values are rounded to simple numbers. Below the deepest node the ground is a uniform half-space.

## Starting model

The inversion starts from a 1-D model that fits the average dispersion curve. Its first guess places 1.1 times each measured velocity at the depth λ/3; for Love waves, the velocity itself at λ/4. The model is then improved step by step until it fits, with smoothing over depth. A profile of your own can be given in `inv.start_model_file`. To see how much the result depends on this choice, run the inversion from different profiles: [Starting models](../gallery/starting_models.md).

Depth smoothing keeps errors in the average curve from making the starting model oscillate, at the cost of weakening thin low-velocity layers. Different profiles can fit the same curve within its error ([Foti et al. 2018](https://doi.org/10.1007/s10518-017-0206-7)), so the curve alone may not tell whether such a layer is there. If boreholes or geology suggest a low-velocity layer, supply a profile that includes it via `inv.start_model_file` and compare with `swant starts`: [If you suspect a low-velocity layer](../gallery/starting_models.md#if-you-suspect-a-low-velocity-layer).

## The 3-D inversion

Let m be Vs at a node, m₀ its starting value and u = (m − m₀)/m₀ the relative change. The program minimizes the sum of three terms:

```math
\underbrace{\frac{1}{S}\sum_i w_i^2\left(\frac{t_i^{\mathrm{obs}}-t_i(m)}{t_i^{\mathrm{obs}}}\right)^2}_{\text{misfit}}
\;+\;\underbrace{\frac{w^2}{n}\left(\|D_h u\|^2+\tfrac14\|D_z u\|^2\right)}_{\text{smoothness}}
\;+\;\underbrace{\frac{d^2}{n}\,\|B\,u\|^2}_{\text{closeness to the start}}
```

- **Misfit.** The mean square of the relative travel-time residuals. S is the sum of all wᵢ², and wᵢ is 1 for normal data. A residual far from the others, more than 3 robust standard deviations from the median of its period, is weighted down: its wᵢ² falls as the inverse of this distance (Huber weights; `inv.outlier_mad`). One wrong value then cannot distort the model.
- **Smoothness.** D<sub>h</sub> takes the horizontal difference of u over a third of a wavelength (and, like B, reduces its weight where depth steps are small), and D<sub>z</sub> takes its curvature with depth; n is the number of unknowns. The weight w is `inv.weight`, 0.15 by default. Because the difference is taken over a fixed fraction of the wavelength, one weight acts alike on fine and coarse grids.
- **Closeness.** It holds the nodes that no wave reaches at their starting value. The weight d is `inv.damping`, 0.03 by default. B reduces the damping where depth steps are small.

The travel times are not linear in Vs, because rays move when the model changes. The program therefore iterates: it traces the rays, computes the derivatives G = ∂t/∂m, solves the linear least-squares problem for the change of the model, and starts again. No change exceeds 0.5 km/s in one iteration, and a change that does not lower the sum is shortened. The iterations end when the sum falls by less than 0.1 %, or after 20 iterations (`inv.iterations`).

`swant inv` uses phase velocities, group velocities or both (`inv.data`). Group velocities see a little shallower than phase velocities at the same frequency.

## Maps of single periods

`swant maps` solves the same problem for one period at a time, with the velocity c or U of that period as the unknown:

```math
\min_v\ \frac{1}{S}\sum_i w_i^2\left(\frac{t_i^{\mathrm{obs}}-t_i(v)}{t_i^{\mathrm{obs}}}\right)^2+\frac{w^2}{n}\|D u\|^2+\frac{d^2}{n}\|u\|^2, \qquad u=\frac{v-v_0}{v_0}
```

v₀ is the median velocity of the period and D takes horizontal differences over a third of its wavelength. This is the common tomography of surface waves ([Barmin et al. 2001](https://doi.org/10.1007/PL00001225); [Lin et al. 2008](https://doi.org/10.1111/j.1365-246X.2008.03720.x)), here with bent rays. The maps are close to the data and are a good first check. A feature that appears in the maps of several neighbouring periods is supported by independent measurements.

## Rayleigh and Love waves together

Rayleigh waves feel the velocity Vsv of shear waves that vibrate vertically, Love waves mainly the velocity Vsh of those that vibrate horizontally. In layered rock or aligned minerals the two differ. This is *radial anisotropy*, expressed by the ratio

```math
\gamma = \frac{V_{sh}}{V_{sv}}
```

γ > 1 is common where layers or minerals lie flat, γ < 1 where cracks or minerals stand upright.

`swant joint` first seeks one Vs that explains both waves. From this model it lets γ vary at every node ([Moschetti et al. 2010](https://doi.org/10.1038/nature08951)). Comparing the two misfits shows whether the data ask for anisotropy at all. γ is an unknown of its own, so its smoothness can be controlled directly ([Hu, Yao & Huang 2020](https://doi.org/10.1029/2019JB018257)). The misfit of the two waves is

```math
\frac{s^2}{2}\left(\frac{\mathrm{MSE}_R}{\sigma_R^2}+\frac{\mathrm{MSE}_L}{\sigma_L^2}\right), \qquad \frac{1}{s^2}=\frac12\left(\frac{1}{\sigma_R^2}+\frac{1}{\sigma_L^2}\right)
```

where MSE is the mean squared residual of Rayleigh (R) and Love (L) waves, and σ² its value when each wave is inverted alone. The wave with more data does not dominate, and each wave counts by how well it can be fitted.

Love waves also depend on Vsv. In a layer with the displacement u and the density ρ,

```math
\omega^2\!\int\!\rho\,u^2\,\mathrm{d}z = k^2\!\int\!\rho V_{sh}^2\,u^2\,\mathrm{d}z + \int\!\rho V_{sv}^2\left(\frac{\mathrm{d}u}{\mathrm{d}z}\right)^2\mathrm{d}z
```

Both terms are kept in the calculation.

### How deep the ratio can be read

γ needs both waves, and Love waves see less deep. `anisotropic_model.csv` gives, for every node, the depth from which its γ comes (`ratio_depth_centre_km`) and the share of the true ratio that is recovered (`ratio_share`). Where this depth is clearly above the node, the value repeats the γ of the layers above. Longer periods of both waves, and so a wider array, extend the depth.

## In the figures of the program

- **1-D model.** The starting model (dashed) and the median of the final model (black) with the profiles of all places in colour.
- **Residuals.** The histogram of the final model is narrower than that of the start and centred on zero. A shifted centre means a systematic error, for example a wrong reference.
- **Vs maps and sections.** Look for structures larger than the resolution of [page 7](7_resolution.md). Stripes along single paths or spots around single stations are signs of bad data or too little smoothing.
- **Log.** The last lines say how the iterations ended. `converged` means that the objective fell, or was expected to fall, by less than 0.1 %. If a line inversion ends with `NOT CONVERGED`, the log also gives the RMS relative velocity change of the last accepted update at each depth, near the stations (within half a horizontal grid spacing), at the other nodes and at nodes with no data sensitivity (DWS = 0 in the final model). A small last update can coexist with further changes, especially at depth. Use the resolution tests to decide what can be interpreted.

How to run the step: [tutorial, inversion](../tutorial/inversion.md).

## Literature

- Direct inversion: [Fang et al. (2015)](https://doi.org/10.1093/gji/ggv080)
- Smooth models: [Constable et al. (1987)](https://doi.org/10.1190/1.1442303); inverse problems in general: [Tarantola (2005)](https://doi.org/10.1137/1.9780898717921)
- Travel times of waves: [Zhou et al. (2004)](https://doi.org/10.1111/j.1365-246X.2004.02324.x)
