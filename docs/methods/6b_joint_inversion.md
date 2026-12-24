# 6b. Joint inversion of Rayleigh and Love waves (`swant joint`)

[中文](6b_joint_inversion.zh.md) | English

**What it does.** The phase travel times of both waves are inverted together, first for one Vs and then for Vsv and the ratio γ = Vsh/Vsv at every node. The ratio measures radial anisotropy.

**How to tell a good result.** Look at the fit before the model: only when one Vs fits both waves clearly worse than each wave is fitted alone do the data ask for anisotropy (below, `fit.csv`). Then read the list of what not to interpret, and test your array with `swant checker --joint`.

## The two models

After `swant inv` of each wave, `swant joint` finds two models from the phase travel times of both, on the grid, depth nodes, starting model, Vs smoothing and iterations of the Rayleigh-wave inversion:

1. **one Vs**: one isotropic Vs for both waves;
2. **Vsv and γ = Vsh/Vsv**: from that model both unknowns are free at every node (radial anisotropy). Releasing the anisotropy in a second step follows Moschetti et al. (2010); γ itself is the unknown, and not Vsh, so that it can be smoothed directly instead of dividing two models of different resolution (Hu, Yao & Huang 2020).

## Forward calculation

In a layered medium with a vertical axis of symmetry Rayleigh waves depend on Vsv and not on Vsh; Vp and density follow Vsv (Brocher 2005 or `inv.vp_vs_ratio`), Vph = Vpv and η = 1 (as Moschetti et al. 2010), so their calculation is that of `swant inv`. Love waves depend on Vsh **and** Vsv: in a layer of thickness h the displacement u obeys

```math
\omega^2\int\rho\,u^2\,\mathrm{d}z = k^2\int\rho\,V_{sh}^2\,u^2\,\mathrm{d}z + \int\rho\,V_{sv}^2\,u'^2\,\mathrm{d}z
```

With h′ = γh, ρ′ = ρ/γ and velocity Vsh in every layer, the isotropic Love calculation gives exactly this velocity (the products ρh, ρVs²h, the shear stress and the integrals are unchanged). Against independent finite-element solutions it is within 0.008 % for c.

The partials split in the same way: the term in u² belongs to Vsh, the one in u′² to Vsv, and ∂T/∂Vsv = γ G_h + G_v, ∂T/∂γ = Vsv G_h, with G_h and G_v the derivatives with respect to Vsh and Vsv. Leaving G_v out, as Hu, Yao & Huang (2020) do, is an approximation: where Vs increases fast with depth it returned 10 % of anisotropy as 6–7 % in our near-surface synthetic models; with the crustal travel times of that paper (5–40 s) it made the anisotropy only 2–3 % (of its value) smaller.

## Misfit

Each iteration is that of the [direct 3-D inversion](6_inversion.md#direct-3-d-inversion) (a full update can overshoot, because the travel times are not linear in the model; the log then says `update x 1 does not lower the objective` and a shorter one is tried, which is part of the search and not an error), with one factor limiting the changes of Vsv and Vsh to 0.5 km/s and both kept within the Vs bounds (the log counts the nodes at them), for

```math
\begin{aligned}
&\min\ \frac{s^2}{2}\left(\frac{\mathrm{MSE}_R}{\sigma_R^2}+\frac{\mathrm{MSE}_L}{\sigma_L^2}\right) + \text{smoothing and damping of } V_{sv} + \text{smoothing and damping of } \gamma, \\
&\frac{1}{s^2} = \frac{1}{2}\left(\frac{1}{\sigma_R^2}+\frac{1}{\sigma_L^2}\right)
\end{aligned}
```

MSE is the robustly weighted mean square of the relative residuals of one wave, so the wave with more data does not decide the model (Julià et al. 2000, equal influence of the two data sets), and σ that of the wave inverted alone (`4_inv`): a wave counts by how well it can be fitted. The terms of γ are those of Vsv with 1 in place of the starting model, their weights `joint.gamma_weight` and `joint.gamma_damping`. γ of the half-space stays 1. With a large γ damping the deepest nodes are drawn to 1 and real anisotropy there disappears.

## Is anisotropy needed? Reading `fit.csv` and `fit.png`

They give the relative travel-time residuals per wave and period of each wave inverted alone, of one Vs, and of Vsv with γ.

- One Vs fits both waves nearly as well as each wave is fitted alone (`ratio_one_vs` near 1): the data do not ask for anisotropy, whatever `anisotropy.png` shows.
- One Vs fits clearly worse, and the means (predicted − observed travel time) of the two waves have opposite signs: negative for Rayleigh waves (the model is too fast for them) and positive for Love waves (too slow) is the pattern of Vsh > Vsv, the reverse that of Vsh < Vsv. With γ free both residuals should fall to about those of the waves alone.
- One wave still fits badly with γ free, or only at its longest periods: suspect the measurements of that wave (higher modes, cycle counts, the azimuths of the horizontal components) before the ground.

There is no accepted threshold; as a measure, two synthetic arrays with noise gave for one Vs, rms: 0.3–0.6 % where the true model is isotropic, 1.0–2.3 % where γ is 1.10 and 0.90 in its two halves (0.2–0.5 % with γ free). A gridded model never fits exactly: some extra misfit of one Vs, and some gain from the additional unknowns, is always there.

## What not to interpret

- γ within 3 % of 1 (grey contours in `anisotropy.png`), and within 6 % where Vp/Vs and density are not known independently. In isotropic synthetic models with even noise, velocity steps between the depth nodes alone gave up to 2.3 %; with Vp and density off Brocher's relations as well, 4–6 % at 0.06–0.2 km. A true Vp/Vs between 1.6 and 2.5 moved the median of γ by +2 to −4 % on the paths of a measured array, no less at depth (the lowest 5 % of the nodes at 2 km by −12 %). Invert with other values of `inv.vp_vs_ratio` to see how much γ changes.
- With most of the noise from one narrow sector, γ within 4 % of 1 over a layered medium and within about 9 % over lateral structure, also after `disp.direction_correction` of the Rayleigh waves (synthetic arrays, 80 % of the energy from 45°). Noise varying smoothly with azimuth added only about 0.1 % (95 % of the nodes within 0.4 %).
- The top of shallow slow basins: −5 to −8 % appeared there in an isotropic synthetic model.
- Anything smaller or deeper than `swant checker --joint` recovers ([section 7](7_resolution.md)): it shows for this array how much of an anomaly of γ comes back and how much of one of Vsv appears as γ.
- Nodes that only one of the waves samples (`dws_rayleigh`, `dws_love` in `anisotropic_model.csv`; dashed boundary or lower panels in the figure), and the deepest nodes, where Love waves see little ([section 6](6_inversion.md#love-waves)) and γ goes back towards 1: 10 % came back as about 6 % there.
- Wrong azimuths of the horizontal components mix Rayleigh into Love waves (two stations both off by δ: about sin²δ of the power, 3 % at 10°, 12 % at 20°; swapped components measure Rayleigh waves for Love waves), and directional noise biases the two waves differently: 1 % in one wave's velocities is about 1 % in γ. Neither can be seen in the fit. Check the azimuths, and correct the Rayleigh waves of an areal array with `disp.direction_correction`; Love waves have no such correction.
- Low or high γ that comes and goes with the smoothing. Where the two waves disagree, the ratio of `joint.gamma_weight` to `inv.weight` decides whether the difference goes into γ or into Vsv. In one measured array 17 % of the surface nodes had γ below 0.8 with the default weights, none with `inv.weight` a quarter as large, and 16 % with both a quarter as large, with similar residuals; in a synthetic model with such low values the weaker `inv.weight` removed them too. Repeat `swant joint` with several values of each weight and interpret only what stays. Values far from 1 at single places are first of all a reason to check the measurements there.
- Thin layers of different velocity are truly anisotropic for long waves (two kinds in equal parts, velocities 20 % apart: 1.7 %; 50 %: 8 %; Backus 1962), so γ by itself does not tell the orientation of minerals or cracks. A tilted axis of symmetry gives a smaller, apparent value.

## How deep the ratio can be read

For the final model `swant joint` works out which depths γ of every node comes from: γ of one whole depth layer after the other is changed and carried through the linear system of the last iteration (the averaging kernels of [section 7](7_resolution.md#averaging-kernels-swant-resolution), summed horizontally). The log gives the medians per depth, and `anisotropic_model.csv` for each node the share of a uniform γ that comes back (`ratio_share`), and the centre and thickness of the depths it comes from (`ratio_depth_centre_km`, `ratio_depth_thickness_km`). Where the centre is shallower than the node, the value repeats the γ above it. On the synthetic line (depth nodes to 0.5 km) the nodes at 0.4 and 0.5 km both had their centre at 0.30 km, averaged over 0.7–0.9 km; 0.75–0.84 of a uniform γ came back there. On the synthetic areal array the deepest node (0.20 km) had its centre at 0.11 km. With the true models the kernels predicted the inverted γ to 0.7 percentage points (median) on both.

This depth is set by the data more than by the smoothing: with both weights of γ a quarter of the default the centre moved from 0.30 to 0.35 km only (areal array: 0.11 to 0.12 km). For one column with the velocities of both waves at 0.5–5 Hz, errors of 0.2–1 % and no information but that γ varies by about 10 %, half of the variance of γ is removed down to 0.3–0.5 times the longest Love wavelength (velocity × period, in the log); where Vp has the scatter of borehole logs ([section 7](7_resolution.md#errors-of-vs-swant-resolution---errors)), the limit was as shallow as 0.04–0.2 times that wavelength in several of these cases. To see deeper, measure longer periods of both waves, which needs a larger array (pairs at least two wavelengths apart); in the calculation, halving the lowest frequency moved the limit from 1.5–2.5 km to 6 km, the bottom of the model. Independent Vp helps next; smaller weights do not.

Group velocities are not used: `inv.data` must be `phase` in both configurations. Azimuthal anisotropy is not considered.
