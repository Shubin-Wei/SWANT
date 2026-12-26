# 7. Resolution (`swant checker`, `swant resolution`)

[中文](7_resolution.zh.md) | English

**What it does.** Two tests say how much of the ground the model can show. The checkerboard puts a known pattern into the starting model, computes its travel times for your paths with noise like yours and inverts them. The averaging kernels tell, node by node, over which width and depth range the final model is an average.

**How to tell a good result.** Checkerboard: correlation and slope in `recovery.csv` near 1 at the depths and cell sizes you want to interpret. Averaging kernels: the width and depth range are smaller than the structure, and the centre of the kernel lies near its node. Neither test shows errors of the measurements themselves.

How to run them and read their figures: [Checkerboard](../howto/checkerboard.md), [Averaging kernels](../howto/averaging_kernels.md).

## Checkerboard (`swant checker`)

Checkerboard test (Lévêque et al. 1993): the starting model times 1 + a sin(πx/s) sin(πy/s) at the nodes the inversion updates (the outer boundary and the half-space stay as they are), a = `checker.amplitude` (default 0.1), s at least twice the grid spacing; with `--flip-depth` the sign changes below that depth.

### Synthetic observations

Travel times of this model are computed for the same pairs and periods, Gaussian noise is added (`checker.noise` auto: 1.4826 MAD of the final travel-time residuals, per period and velocity kind, so the test is about as noisy as the data; Rawlinson & Spakman 2016), and the data are inverted with the same settings.

### Recovery statistics

`recovery.csv` gives, per depth, the correlation and the through-origin regression slope of recovered on true perturbation (Σ true × recovered / Σ true²) at the nodes with data (DWS > 0); for a line array, only nodes within half a horizontal grid spacing of a station are counted, because values away from the line come from smoothing. The slope quantifies the overall amplitude recovery at that size. DWS (derivative weight sum) is the sum of absolute travel-time derivatives with respect to a model node. Lateral resolution widens with depth as the sensitive surface-wave wavelengths grow and long-period path counts decrease, so resolution depends on scale and depth, motivating tests at sizes matching shallow to deep wavelengths (Lévêque et al. 1993; Rawlinson & Spakman 2016).

### Line-array patterns

For a line array (`data.array: line`): the pattern is 1 + a sin(π(u/s − shift)), u along the line and shift in cell widths, so the line sees the full amplitude wherever it lies in the grid; because only nodes near stations are scored, a single pattern depends on where anomaly peaks and zero-crossings fall relative to stations and to the synthetic noise realization, so `swant checker` runs four along-line phases (0 and 1/2 cell shift, both polarities; Zelt 1998; Rawlinson & Spakman 2016). `recovery.csv` holds the four-phase mean, the log reports the mean and min–max range per depth, and `model.csv` and the along-line sections in `checker.png` show the unshifted pattern.

## Checkerboard of the joint inversion (`swant checker --joint`)

Run with the configuration of the Rayleigh waves once `swant inv` of both waves has finished, it tests `swant joint` ([section 6b](6b_joint_inversion.md)). Because Love waves depend on both unknowns, an error in Vsv can be taken up by γ = Vsh/Vsv and the reverse, so three true models are inverted, as by Hu, Yao & Huang (2020): the checkerboard p above in both (Vsv = start × (1 + a p), γ = 1 + a p), in Vsv only, and in γ only. The amplitude a, `checker.amplitude`, is the same for both, so what leaks can be read as a share of what was put in.

The travel times of both waves are computed for their pairs and periods, with noise as above, taken for each wave from the residuals of its own inversion; the two waves get different random numbers (with the same ones their errors would partly cancel in γ). They are inverted as the data: the weights of the waves, the smoothing and damping of Vsv and γ and the iterations of `swant joint`, first one Vs and then both unknowns. A line array uses the four phases above, that is twelve inversions; an areal array three, each as long as `swant joint`.

`recovery.csv` and `recovery.png` give for every true model, parameter and depth, at the nodes where both waves have data, the slope of the recovered perturbation on the pattern and their correlation, and the rms of recovered − true (`rms_error_percent`). For a parameter that has the pattern the slope is the share that comes back (1 is right). For the one that has not it should be 0 and is the share that leaked from the other, with its sign; leakage that does not follow the pattern shows in the rms error only. `pattern_<case>.png` and `model_<case>.csv` hold the input and recovered models.

## Averaging kernels (`swant resolution`)

The last iteration minimizes a quadratic function with the matrix GᵀG + P: G the weighted travel-time derivatives in the final model, P the smoothing and damping of [section 6](6_inversion.md). Its resolution matrix (Backus & Gilbert 1968; Aster et al. 2013)

```math
R = (G^T G+P)^{-1}G^T G = P^{-1}G^T\left(I+G P^{-1}G^T\right)^{-1}G
```

says what each node is: m = m₀ + R (m_true − m₀) plus the effect of the data errors, so row i of R is the averaging kernel of node i. It differs from a sensitivity (depth) kernel ∂c/∂Vs, which is a property of one period in one model and enters G: the averaging kernel combines the sensitivities of all periods and paths with the smoothing and damping.

The second form (Tarantola 2005) needs only a matrix of the size of the data and is evaluated directly, without iteration or random sampling. The trace of R is the number of parameters the data resolve.

For the relative perturbation δVs / Vs₀, `resolution.csv` gives of each kernel

- the horizontal resolution: two standard deviations of the Gaussian that fits the kernel summed over depth (Levshin et al. 2005), at least the grid spacing. The Gaussian is centred at the node, so for a kernel displaced from its node this number is too small and has to be read with the next one;
- the centre offset: the horizontal distance from the node to the centre of the same kernel, x_c = ∫x A² dS / ∫A² dS, about which the spread of Backus & Gilbert (1970) is smallest. Fichtner & Trampert (2011) call such a displacement distortion. Where it is not small against the horizontal resolution, the value belongs beside the node;
- the centre and thickness of the depth range averaged: centre and spread of Backus & Gilbert (1970) of the kernel summed over each depth, 12 ∫(z − z_c)² A² dz / (∫A dz)², which is L for a boxcar of length L. The layer of a node reaches to the middles of the intervals above and below it, that of the first node from the surface;
- its sum: 1 where a uniform perturbation is recovered in full, 0 where the starting model stays.

The figure shows kernels of up to three depths as a map and a section each (as Zaroli 2019), and the contribution of every depth layer to every depth.

## Errors of Vs (`swant resolution --errors`)

With `--errors` the command
adds to `resolution.csv` the standard deviation of Vs (`sd_percent`) and its five parts, and to the log their medians by depth. It is that of the model value about the true Vs *averaged with the averaging kernel*; structure smaller than the kernel is not an error in this sense. The last iteration is linear, so an error of the travel times, or of the calculated velocities, is carried to the model by the matrix (GᵀG + P)⁻¹Gᵀ, without repeating the inversion:

| Part | What it is |
|---|---|
| `random` | the residuals after the inversion, grouped by station, so that the values of one pair and of one station may be correlated in any way (the variance for data in pairs of Aronow, Samii & Assenova 2015) |
| `vp` | Vp differs from the relation used by its scatter in borehole logs, a factor of 1.25 − 0.0663 Vs (Vs in km/s; Nagashima & Kawase 2021), the same at all depths; the lower Vp is at least √2 Vs (a Poisson ratio of 0), which matters with a small constant `inv.vp_vs_ratio`; Rayleigh waves only |
| `steps` | between two depth nodes Vs may be a step at an unknown depth instead of a straight line |
| `half_space` | the fixed half-space is off by the change of Vs over the last interval |
| `linear` | what the linear averaging leaves out between the starting and the final model |

The scatter of Vp is usually the largest part, and grows with depth.

The variance of `random` and the scatter in `vp` follow the papers named in the table; that the scatter acts as one factor at all depths is an assumption. The parts `steps`, `half_space` and `linear`, and adding the squares of the five, are SWANT's own derivation. The option is off by default.

Errors that all pairs have in common are not in it: directional noise, a wrong reference, attenuation. An error of 1 % in all velocities changes Vs by about 1 % at most depths, and by more at the deepest nodes. Next to sharp steps of velocity near the surface the estimate can be too small.
