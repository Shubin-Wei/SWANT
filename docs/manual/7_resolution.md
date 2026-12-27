# 7. Resolution and errors

[中文](7_resolution.zh.md) | English

An inversion always returns an image. Two questions decide what can be read from it: *How small a structure can it show?* That is the resolution. *How far off can a value be?* That is the error. SWANT answers the first with checkerboards and averaging kernels, and the second with an estimate of the standard deviation of Vs.

## Checkerboards

`swant checker` asks: if the ground were a checkerboard, would we see it? It takes the starting model V₀ and adds a pattern with squares of the size s:

```math
V(x,y) = V_0\left[1 + a\,\sin\frac{\pi x}{s}\,\sin\frac{\pi y}{s}\right], \qquad a = 0.1
```

The travel times of this model are computed for your stations and periods. Random errors as large as the residuals of your data are added, and the result is inverted with your settings. Where the pattern comes back, structures of the size s can be seen.

![Checkerboards of three sizes recovered with rays and with waves](../figures/manual/checkerboards.svg)

*Array of 64 stations about 2 km apart, waves 2 km long, errors of 1 %. (a–c) Input. (d–f) Recovered from travel times along rays. (g–i) Recovered along rays from travel times of waves. Percentages: amplitude recovered.*

The largest squares, twice the wavelength, return almost completely. Squares of one wavelength return with 65 % of their amplitude when the travel times are those of rays (e), but only with 30 % when they are those of real waves (h). Squares of half a wavelength are lost.

This shows the limit of the usual test. It computes and inverts its data in the same way, with rays, and is too favourable for structures of about a wavelength and below. **Whatever the checkerboard shows, do not interpret structures smaller than about one wavelength** in a model made with rays. With `inv.travel_times: waves` the test uses waves too.

**How to use the test.** Run several sizes. Deep layers need larger squares, because the waves that reach them are longer. `recovery.csv` gives two numbers for each depth: the correlation between input and result (1: the same pattern) and the slope (1: the full amplitude). With `--flip-depth` the pattern changes sign at a given depth, which tests the vertical resolution. For a line of stations the squares alternate along the line and with depth.

`swant checker --joint` tests the joint inversion. It puts the pattern into both unknowns, into Vsv only, and into γ only. The last two show how much of one unknown leaks into the other.

A checkerboard tests one kind of structure. It is good at showing where paths are missing. It does not tell the resolution at a single point ([Lévêque et al. 1993](https://doi.org/10.1111/j.1365-246X.1993.tb05605.x); [Rawlinson & Spakman 2016](https://doi.org/10.1093/gji/ggw084)). That is the task of the averaging kernel.

## Averaging kernels

Every value of the model is an average over the ground around it. The *averaging kernel* shows over which part.

![Wanted average and actual average at one point](../figures/manual/freissler2024_fig1.png)

*Section through the Earth. Left: the average one would like to have at the point in the middle. Right: the average the data allow. Yellow: stations and sources. Figure 1 of [Freissler et al. (2024)](https://doi.org/10.1093/gji/ggae178), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

In the right panel most of the average lies where it should. A part is smeared upwards along the paths. The value at this point contains a little of the structure up there.

`swant resolution` computes these kernels for the final model. With G the derivatives of the travel times and P the matrix of the smoothing and damping of [page 6](6_inversion.md#the-3-d-inversion), the model m found by the inversion is related to the true one by the *resolution matrix* R:

```math
m - m_0 = R\,(m_{\mathrm{true}}-m_0) + \text{errors}, \qquad R = (G^{\mathsf T}G+P)^{-1}G^{\mathsf T}G
```

Row i of R is the averaging kernel of node i. With perfect data and no smoothing R would be the identity: each node would see only itself.

`resolution.csv` sums up each kernel in a few numbers:

| Number | Meaning | Good when |
|---|---|---|
| Horizontal resolution | two standard deviations of the Gaussian that fits the kernel ([Levshin et al. 2005](https://doi.org/10.1016/j.pepi.2004.10.006); [Barmin et al. 2001](https://doi.org/10.1007/PL00001225) fitted a cone) | smaller than the structure |
| Centre offset | horizontal distance from the node to the centre of the kernel | small against the resolution |
| Depth centre and thickness | depth range of the average ([Backus & Gilbert 1970](https://doi.org/10.1098/rsta.1970.0005)) | centre close to the depth of the node |
| Sum | share of a uniform change that is recovered | near 1; at 0 the starting model remains |

The horizontal resolution L = 2σ says how much of a structure is left. Averaging with the Gaussian of the kernel leaves at the centre of a square body of the width s the share erf(s/(√2 L))², and of a checkerboard with cells of the width s the share exp(−(πL/2s)²):

| Width s | Single body | Checkerboard |
|---|---|---|
| L | 47 % | 8 % |
| 1.5 L | 75 % | 33 % |
| 2 L | 91 % | 54 % |
| 3 L | 99 % | 76 % |

An averaging kernel is not a sensitivity kernel ([page 1](1_noise_and_surface_waves.md#how-deep-a-wave-sees)). The sensitivity kernel belongs to one frequency. The averaging kernel combines all frequencies, all paths and the smoothing.

`swant maps` gives the same horizontal resolution for each velocity map.

## Errors of Vs

With `swant resolution --errors` the table also gives the standard deviation of Vs at every node (`sd_percent`). It is the difference to expect between the model and the true Vs *averaged with the kernel*. Small structure that the kernel blurs is a matter of resolution and does not count as an error. Every error δt of a travel time goes into the model by the same matrix,

```math
\delta m = (G^{\mathsf T}G+P)^{-1}G^{\mathsf T}\,\delta t
```

Five parts are computed and their squares added:

| Part | Origin |
|---|---|
| `random` | travel-time residuals left after the inversion; values that share a station may be correlated ([Aronow et al. 2015](https://doi.org/10.1093/pan/mpv018)) |
| `vp` | Vp differs from the relation used, by the scatter seen in borehole logs ([Nagashima & Kawase 2021](https://doi.org/10.1093/gji/ggab037)); Rayleigh waves only |
| `steps` | Vs may jump between two depth nodes instead of changing evenly |
| `half_space` | Vs below the deepest node is not known |
| `linear` | the relation between Vs and travel time is not exactly linear |

Over most depths `vp` and `random` are the largest. At the deepest nodes `half_space` can exceed all others. The estimate covers errors that differ from pair to pair or follow from the assumptions above. An error common to all pairs, for example from noise on one side or from a wrong reference, shifts the whole model: 1 % in all velocities changes Vs by about 1 %. Such errors are found on [page 5](5_dispersion.md#corrections).

## A checklist before interpreting

1. The structure is wider than the horizontal resolution at its depth, and wider than about one wavelength.
2. The centre of the averaging kernel lies near the node.
3. The change of Vs is larger than two standard deviations.
4. The structure appears in the maps of several neighbouring periods.
5. It stays when the starting model or the smoothing weight changes.

## In the figures of the program

- **Checkerboard.** The first panel shows the input, the others the result at each depth. Compare position first, then strength.
- **Resolution maps and sections.** Warm colours mean fine resolution. It is best in the middle of the array and coarser with depth and towards the edge.
- **Averaging kernels.** A map and a section for each depth. A compact dark spot at the node is good. A long tail shows from where structure leaks in.
- **Error maps.** Compare them with the anomalies of Vs at the same depth.

How to run the tests: [tutorial, checks](../tutorial/checks.md).

## Literature

- Resolution matrix: [Backus & Gilbert (1968)](https://doi.org/10.1111/j.1365-246X.1968.tb00216.x), Aster et al. (2013)
- Use and misuse of tests: [Rawlinson & Spakman (2016)](https://doi.org/10.1093/gji/ggw084)
