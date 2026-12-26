# 6. 3-D inversion (`swant inv`)

[中文](6_inversion.zh.md) | English

**What it does.** The travel times of all pairs and periods are inverted directly for shear velocity Vs on a 3-D grid, without velocity maps in between. A 1-D model that fits the average curve is the start; each iteration traces the rays anew and improves the model, held smooth and close to its start where the data say nothing.

**How to tell a good result.** The log ends with `converged`; the starting model fits the average curve (`start_model.png`); the residuals fall and show no period that stays badly fitted (`residuals.png`); few nodes reach the velocity bounds. A good fit does not say what is resolved: that is [section 7](7_resolution.md).

## Data and period selection

The accepted phase velocities, group velocities or both (`inv.data`: `phase` by default, `group`, `both`) are sampled at every fifth 1-2-5 grid frequency: 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k Hz (7 per decade, 25–50 % apart). Available endpoints are also retained if their ratio to the nearest selected frequency (larger divided by smaller) is at least 1.15; if no grid frequency is available, both endpoints are kept. This reduces redundancy of overlapping Gaussian filters (half-gain relative half-width √(ln 2/5) ≈ 37 % for α = 5). Velocities of pairs between identical locations are averaged. The data term uses relative travel-time residuals, with robust weights for outliers; phase and group data have the same treatment. Measurement jackknife errors are used for measurement QC.

## Depth grid

The grid follows from the median velocity of each period over the pairs, for each kind used (a period needs max(5, min(50, floor(pairs/4))) pairs; a period with fewer is not used in the 3-D inversion either). Wavelengths (velocity × period) come from the phase velocities, or from the group velocities when only these are used. Depth nodes from 0, in steps of max(shortest wavelength/4, depth/4), to the first node past half the longest wavelength (the usual estimate of the investigation depth, Foti et al. 2018, sect. 4.2.3); the last node is a fixed half-space.

The depths are round: the first step is the quarter wavelength rounded to 1, 2 or 5 × 10^k km, and from four such steps the next node is proposed at 1.25 times the previous depth, rounded to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k km (the round numbers of the inversion frequencies, neighbours 25–50 % apart), e.g. 0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75 km.

## Starting model

The 1-D model is a damped, smoothed Gauss–Newton inversion of ln Vs that fits the average curves used. The data term is the mean squared relative velocity residual across the observations. The iteration starts from Vs = 1.1 v at the depth v T / 3 of each average velocity v (the wavelength-depth approximation for initial models, Foti et al. 2018; a uniform start can end in a fast lid over a slow half-space when only group velocities are fitted); the smoothing acts on the depth gradient of ln Vs of the model itself (Shaw & Orcutt 1985; Constable et al. 1987), so repeated steps minimize the same model penalty, with a pseudo-Huber penalty (Charbonnier et al. 1997): quadratic for small gradients, linear for steep ones, so that a velocity step stays between two nodes instead of being spread into a gradient. The depth coordinate is normalized by model depth; the transition gradient is the range of ln v of the average curves.

The 1-D solver uses smoothing 0.003, step damping 0.015, forward differences of 1 % in Vs, at most 14 iterations, and clips each ln Vs step to ±0.15 (early stop below 10⁻⁵). A model file can be given instead (`inv.start_model_file`).

## Forward calculation

Vp and density from Vs by Brocher (2005), or Vp = `inv.vp_vs_ratio` × Vs (density still Brocher's; Limits); phase and group velocities from DSurfTomo's surfdisp96 (Herrmann 2013; Fang et al. 2015), tested against the original Fortran at the same root-search step (`swant/inversion/dsurf_disp96.py`), and analytical Rayleigh eigenfunction depth kernels (`sregn96` / Rodi 1975 in `swant/inversion/dsurf_sregn.py`, with finite-difference fallback for failed roots, nonfinite kernels or strong low-velocity channels).

The root search steps 0.0005 km/s (DSurfTomo: 0.005). Where two modes come closer than the step, under a low-velocity layer or a steep increase of Vs with depth, the search jumps to a higher mode, and only sometimes finds no root at a later period; a column where a root is still missed is solved again with 0.00005 km/s. The same phase calculation gives the reference curve from a model.

For the analytical kernels, define the decay above the deepest layer slower than phase velocity c as D = Σ k h √(1 − (c/Vs)²), summing over faster layers above it (k = 2π/(T c), using the flattened layers). If D > 7.5 for any period (either phase root for U), or an analytical partial fails, recompute the column kernels by centred Vs differences at ±0.5 %, including the Vp and density dependence.

With `data.topography` the wave fronts and rays run over the ground ([section 5](5_dispersion.md#steep-ground-datatopography)). `dsurftomo/surfdata.dat` then holds the distance on the map over the travel time, and `dsurftomo/topography.npz` the slopes; the original DSurfTomo does not read the second file.

## Attenuation

With `inv.qs` the dispersion caused by attenuation is taken out of the velocities before the inversion. The wave speeds of a layer grow with frequency as V(f) = V(f₀)(1 + e), e = ln(f/f₀)/(πQ) (Liu et al. 1976), f₀ = `inv.qs_reference_hz`. Where e is the same in all layers and for P and S waves, all speeds at the frequency f are multiplied by one number; with the frequency divided by it, the wavelengths and the wave equation stay the same. So with f′ = f/(1 + e), exactly,

```math
c(f) = (1+e)\,c_0(f'),\qquad U(f) = \frac{(1+e)\,U_0(f')}{1-\frac{1}{1+e}\frac{\mathrm{d}e}{\mathrm{d}\ln f}}
```

c₀ and U₀ the velocities of the elastic medium with the speeds V(f₀). Each measured velocity is inverted as the elastic one at f′; the periods in the results of `4_inv` are therefore those of f′, a few percent from the measured ones. Where Q changes with depth, 1/Q is averaged for each period with the sensitivity of its phase velocity in the 1-D starting model (the log lists the averages).

Against velocities calculated with the wave speeds of every layer at every frequency, on a model with Vs 0.5–3 km/s: with Q = 20 at all depths the effect is up to 4.8 % at 0.6–5 Hz and less than 0.01 % is left; with Q growing from 10 at the surface to 60 at 1 km it is up to 5.8 % (phase) and 8.7 % (group), and at most 0.2 % is left. With the Q of P waves twice that of S waves at most 0.14 % is left at 0.75–5 Hz (0.34 % at 0.5 Hz, Q = 20). In the inversion of a synthetic line with Q = 20 the change of Vs that attenuation causes fell from 3.1 to 0.7 % (median). Where Q changes with depth (Q = 20 Vs, the same profile given to `inv.qs`) it fell from 2.5 to 0.7 %: about three tenths of the effect remain there. What is left follows the 1-D starting model, which reacts to the small shift of the periods.

## Love waves

With `data.wave: love` the same inversion takes Love-wave travel times and the unknown is Vsh, the velocity of horizontally polarized shear waves (the files keep the name `vs_kms`). Rayleigh and Love waves are inverted separately, one `output_dir` each; `swant joint` ([section 6b](6b_joint_inversion.md)) combines them. In an anisotropic medium Love waves depend on Vsv as well, so where Vsh and Vsv differ this inversion of Love waves alone gives a mixture of the two, not Vsh itself. What differs from Rayleigh waves:

- the period equation is the Love branch of surfdisp96 (`dltar1`, Haskell–Thomson), with the density of the flattened Earth ρ (a/r)⁻⁵ (Rayleigh ρ (a/r)^−2.275; both as in surfdisp96); it is tested bit for bit against the Fortran;
- the partials are those of `slegn96` (Herrmann 2013; `swant/inversion/dsurf_slegn.py`): for each layer ∂c/∂Vs = c ρ Vs ∫(u² + u′²/k²) dz / I₁ and ∂c/∂ρ = (c/2) ∫(Vs²(u² + u′²/k²) − c² u²) dz / I₁, u the displacement, k the wavenumber, I₁ = ∫ρ Vs² u² dz. Vp does not enter (`inv.vp_vs_ratio` has no effect); the density follows Vs by Brocher (2005). Group velocity, mapping to the nodes and the finite-difference fallback for D > 7.5 are those above;
- a Love mode exists only while it is slower than the half-space below. Towards this cutoff its energy moves into the half-space, c goes to the Vs of the half-space and ∂c/∂Vs at the nodes above it to zero (Aki & Richards 2002, chapter 7). In a column whose layers are too fast for a mode at some period, the inversion therefore takes the Vs of the half-space for c and zero for the derivatives: both are continuous there, and the other columns and periods are not affected. Such a period says nothing about the column; the log gives the number of these columns;
- the 1-D inversion starts from Vs = v at the depth v T / 4: Love waves sense shallower, about a quarter of a wavelength in velocities growing as a power of the depth (Haney & Tsai 2020, quoted by Muir et al. 2022). In six models from gradients to layers, half of the sensitivity of c to ln Vs lies above 0.14–0.23 wavelengths (Rayleigh 0.33–0.37) and 90 % above 0.33–0.58 (Rayleigh 0.60–0.66). The half-space starts at the power law through all wavelengths of the average curve (least squares in logarithms; phase velocities where there are any), continued to its depth, and does not fall below that value: it stays fixed in the 3-D inversion, which therefore cannot make the Love waves of any path faster than it. The longest periods have the fewest pairs; a law through the last two alone gave a half-space no faster than the average velocity where the last average was slightly low.

The depth nodes (to half the longest wavelength) and the horizontal spacing (a third of the median wavelength) keep their rules. The nodes below about a third to a half of the longest wavelength are therefore hardly constrained by Love waves and rest on the smoothing; the deep half-space is kept because the mode needs it. See `swant resolution` and `swant checker` for the depths that are resolved.

Where velocities differ strongly between the paths, the average Love curve belongs to no single 1-D model (it was about 1 % off in two synthetic arrays), and a model that follows it closely oscillates with depth. The 1-D smoothing is therefore ten times that of Rayleigh waves: the median error of the 3-D model fell from 16.4 to 6.4 % on a line and from 12.5 to 11.2 % on an areal array with a wide slow basin (Rayleigh 5.7 and 4.5 %). The 3-D inversion keeps much of the error left in the starting model: look at `start_model.png` first.

If the Rayleigh waves of the array have been inverted, give their `start_model.csv` in `inv.start_model_file` and its depths in `inv.depths_km`: the nodes chosen for Love waves are shallower, and so is their half-space, which can come out too slow where velocities differ strongly between the paths. The log gives the share of the measured velocities faster than the half-space, which no model above it can fit. In one measured array it was 20 %, with 42 % of the misfit; with the nodes and the starting model of the Rayleigh waves it was 0.1 %, and the relative residual fell from 4.5 to 4.2 %. In a synthetic array without noise a half-space 12 % too slow raised the median error of Vs from 2.7 to 4.0 %, and one 36 % too fast to 4.1 %.

## Direct 3-D inversion

The method is that of DSurfTomo (Fang et al. 2015; `swant/inversion/dsurf_*.py`). The unknowns are Vs on a 3-D grid. Its horizontal spacing `inv.grid_km` is by default the median wavelength of all measured values (all measured phase velocities at frequencies within `inv.band_hz`, or group velocities for group-only inversion) / 3, rounded down to 1, 1.5, 2, 3, 4, 5, 7.5 × 10^k, because the lateral resolution of surface waves is about a wavelength.

Each iteration traces the rays of every period in the current phase- or group-velocity maps with the fast-marching method (Rawlinson & Sambridge 2005; DSurfTomo's CalSurfG, from FMST), computes the depth kernels, and solves for the update of Vs:

```math
\min\ \frac{1}{S_W}\left\|W\,\frac{G\,\Delta m-r}{t_{\mathrm{obs}}}\right\|^2 + \frac{w^2}{n}\left(\left\|D_h(u+\Delta u)\right\|^2 + 0.5^2\left\|D_z(u+\Delta u)\right\|^2\right) + \frac{d^2}{n}\left\|B(u+\Delta u)\right\|^2
```

r = t_obs − t_pred is the travel-time residual, t_obs the observed travel time, G the travel-time derivative, W = diag(w_i) the Huber IRLS weights, S_W = Σ w_i², and n the number of parameters. The relative velocity perturbation from the starting model m₀ is u = (m − m₀) / m₀ with update Δu = Δm / m₀.

The regularization weights are w = `inv.weight` and d = `inv.damping`. The horizontal first differences D_h are multiplied by (λ/3)/h, λ the median wavelength of the travel times and h the grid spacing: they measure the change of u over a third of a wavelength, the discrete form of its gradient, so the same weight smooths a model equally on any grid (a plain difference of neighbours shrinks with h, and a finer grid would be smoothed less). D_h and the diagonal damping B use the square root of each node's depth support divided by the median inverted interval, capped at one.

The vertical operator D_z penalizes twice each interior node's deviation from the line through its neighbours, scaled by the square root of the median interval over the shorter adjacent interval. At each end of the inverted interval a reflected neighbour supplies the vertical difference, with half the squared weight of a full cell.

The main differences from DSurfTomo are below.

- smoothing and damping act on the model (Occam's "jumping" form; Constable et al. 1987), so that they hold the final model instead of adding up over the iterations; the result still changes with the number of iterations, since each one traces the rays anew, updates Huber weights anew, limits the update to 0.5 km/s and keeps Vs within its bounds. The limit scales the whole update by one factor, as SimPEG does (Cockett et al. 2015); DSurfTomo clips each node, which changes the direction of the update;
- the update is checked before it is accepted (backtracking line search with Armijo's condition; Nocedal & Wright 2006, sect. 3.1): while the misfit plus the model terms do not fall, the step is shortened, at most four times, to the minimum of the parabola through what is known along the update, but to between a tenth and half of the last step (Nocedal & Wright 2006, sect. 3.5; as `scipy.optimize`). The iterations end as converged when an update lowered the objective by less than 0.1 % (pyGIMLi stops in the same way, at 1 %), or when no more than that can be expected of the next one: by half of gradient times update (the Newton decrement; Boyd & Vandenberghe 2004, sect. 9.5.1), or by the parabola after a step that failed. The first of these alone is not enough: near the end the travel times stop following the straight-line prediction, and updates that promise 0.2–3 % bring 0.01–0.1 %. The iterations end at the latest after `inv.iterations` (20; the examples needed 4–19). The log says how they ended (`end of the iterations`): converged, no further update accepted (none lowered the objective, or the Vs bounds leave none that could: widen `inv.vs_min_kms` and `inv.vs_max_kms` then), or all iterations used while the objective still fell, with the decrease of the last one. DSurfTomo always takes the full step, which on lines with strong anomalies overshot and raised the misfit again;
- data and model terms are dimensionless and normalized by S_W and n, with dimensionless default weights w = 0.15 and d = 0.03 (relative travel-time misfit and relative velocity perturbation); `swant lcurve` (Hansen 1992; Hansen & O'Leary 1993) can still be used to inspect the misfit–roughness trade-off: the corner is found with the triangle method for few points (Castellanos et al. 2002) on logarithmic axes: at each point the sharpest angle between an earlier point and the last one, a corner only below 7π/8 (157.5°). A curve without such a bend recommends no weight; `lcurve.csv` lists the angles. The method leaves out a weight whose residual and roughness are both larger than another's (a regularized solution trades one for the other; such an inversion, usually at a small weight, did not reach it);
- station geometry, fast marching and rays use double precision to reduce rounding error on dense grids;
- the least-squares problem uses double-precision LSMR with column scaling (Fong & Saunders 2011; Paige & Saunders 1982). The tolerances are 10⁻⁶, with condition limit 10⁸ and iteration limit min(m,n); premature stopping is logged;
- small sensitivities are left out of the matrix relative to the row: vertices of the ray derivative ∂t/∂c, and entries, below 10⁻³ of the largest |∂t/∂c| of the row. DSurfTomo leaves out what is below 10⁻⁴ s²/km on every grid, but ∂t/∂c shrinks with the grid spacing: on synthetic arrays this removed less than 0.1 % of the sensitivity of a path on a 1 km grid (median), 7 % on a 20 m grid and 18 % on a 10 m grid; relative to the row it is 0.1 % on all three;
- for group travel times the ray and the derivative −ds/U² are taken in the group-velocity map, like the time itself, so that G is the derivative of the computed times; DSurfTomo takes them in the phase-velocity map.
- the derivative is integrated along the whole ray: DSurfTomo stops the ray within two steps (one coarse node spacing) of the source without adding that last segment, gives a receiver that close a zero row, and where a step crosses a B-spline cell face adds the weights of its start, taken in the old cell, to the vertices of the new one. A ray point that oversteps the north or west edge of the grid by less than one cell is moved back to the edge; DSurfTomo leaves it outside, where the interpolated velocity passes through zero and the weights of that ray can grow ten thousandfold. On a line of short pairs the missing segment is a large part of each path.

The first two differences define the units of `inv.weight` and `inv.damping` in SWANT; the original DSurfTomo regularization weights use different scaling.

## Travel times of waves (`inv.travel_times: waves`)

By default the travel times and their derivatives are those of rays. A wave of wavelength λ sees a band around the ray, about √(λ × distance) wide, and passes a body smaller than λ with much less delay than the ray through it; along rays such a body comes out too weak ([Image bodies about as small as the wavelength](../howto/wave_travel_times.md#when-to-use-it)). With `waves` the phase travel times are computed from the wave itself (`swant/inversion/waves.py`). On the phase-velocity map c of a period a surface wave obeys, without conversion to other modes (Wielandt 1993; Tape et al. 2007; Peter et al. 2007),

```math
\nabla^2 G + \frac{\omega^2}{c^2}\,G = -\delta(\mathbf{x}-\mathbf{x}_A)
```

G_AB, the field at station B of a source at A, is what the cross-correlation of the two converges to. The travel time t follows from its phase as in the measurement, arg iH₀(ωt) = arg G_AB. The derivative with respect to the map comes from the fields of the two stations (reciprocity):

```math
\frac{\partial \ln G_{AB}}{\partial c(\mathbf{x})} = -\frac{2\omega^2}{c^3}\,\frac{G_A(\mathbf{x})\,G_B(\mathbf{x})}{G_{AB}}
```

Both fields are those of the current map, so this is the exact derivative of the computed times, and bending, diffraction and multiple scattering are contained; on a uniform map it is the phase kernel of Zhou, Dahlen & Nolet (2004, their equation 6.3). The depth kernels and everything after them stay the same.

- The iterations begin with rays and go on from their model with waves, each at most `inv.iterations`: the phase leaves the number of cycles open, and SWANT takes the one next to the observed time, which needs a model within half a cycle of the truth. The residual of a pair can then not exceed half a cycle, so a wrong cycle count of the measurement does not show in it.
- The measurement filter passes a packet about a period long. What is scattered so far from the ray that it arrives after the packet does not change the measured phase; the derivatives carry the envelope of the filter at that delay (Zhou et al. 2004, section 3.3, do the same with their taper). This also keeps the matrix sparse.
- The equation is solved on a square grid of 10 nodes per wavelength with a fourth-order 9-point scheme and absorbing layers (Chen et al. 2013; Berenger 1994). On a uniform map the times are within 0.0014 periods of the exact ones.
- Group travel times stay those of rays.
- It costs time and memory: [how much](../howto/wave_travel_times.md#limits), and when it is worth it.

The same setting holds in `swant maps`, `swant lcurve`, `swant checker`, `swant resolution` and `swant joint`.

## Robust weighting

Relative residuals further than `inv.outlier_mad` × 1.4826 MAD from the median of their period receive Huber IRLS weight √(k × scale / |r − med|) instead of 0 (Rousseeuw & Croux 1993; k = 3 is "very conservative", Leys et al. 2013), bounding outlier influence while letting coherent anomalies converge. Computed per period and velocity kind; periods with fewer than 20 rows pool neighbouring periods of the same kind until enough rows are available, and a zero MAD leaves the weights at one.

The project in `4_inv/data/dsurftomo/` is in DSurfTomo's file format and runs with the original program (after setting DSurfTomo's own regularization weights; a constant Vp/Vs would also require implementing that material relation in its forward solver).

The joint inversion of Rayleigh and Love waves for radial anisotropy is in [6b. Joint inversion](6b_joint_inversion.md).
