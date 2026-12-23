# 8. Limits

[中文](8_limits.zh.md) | English

What the method cannot do, or does only under conditions, with the size of the effect where it has been measured. The numbers come from the synthetic tests of [section 9](9_accuracy.md) unless stated otherwise.

## Directional noise

Isotropic noise is assumed. Directional noise can introduce a systematic bias in phase velocities (Tsai 2009); neither branch setting corrects this bias. For areal arrays `disp.direction_correction` takes it off phase velocities ([section 5](5_dispersion.md)), assuming plane waves: sources inside or near the array are not described. It removes less where higher modes or strong lateral changes add to the correlations. A line array does not show where the noise comes from and has no correction.

## Higher modes

The method targets the fundamental Rayleigh mode; a higher mode of comparable amplitude mixes with its phase (synthetic results in [section 9](9_accuracy.md)). The two separate only over an aperture or path of about 2π / (k₀ − k₁), k₀ and k₁ their wavenumbers, 5–8 km at 0.8–1.1 Hz in the example model. A structure smaller than that, sensed at such frequencies, is recovered weakly or not at all on a line, and its signal can appear too deep (the line example shows a false high of about +13 % at 2–3 km below the pluton, which lies at 0.6–1.6 km; +7 to +9 % with the true dispersion).

A slow basin leaves a weak false low beneath it (−3 to −4 % below the −30 % basin of the areal example).

## Topography

Topography is ignored: distances are on the ellipsoid. Over steep terrain the path along the surface is longer than that distance, and the measured velocities are lower than those of the ground by the same ratio, potentially a few percent where the path crosses steep slopes.

## Vp/Vs and density

By default Vp and density follow Brocher (2005). For very low Vs (0.25–0.4 km/s), Brocher's Vp/Vs is approximately 4.2–5.7. If the actual Vp/Vs is lower, predicted phase velocities and inferred Vs can be biased. For known dry shallow ground, a physically justified constant (e.g. 1.8) can be set with `inv.vp_vs_ratio`. It applies at all depths to the starting model, 3-D inversion, checkerboard and model references. Density continues to use the original Brocher Vp(Vs).

## Rays of group travel times

Group travel times are computed along rays in the group-velocity map. In theory the group time is the group slowness integrated along the phase ray (the ray of the phase-velocity map); the two differ where the two maps bend the rays differently, and only `inv.data: group` and `both` are affected. On the two synthetic structures the group times are within 0.15 % of the exact integral for 95 % of the pairs and periods (at most 0.44 %, in and around a basin 30 % slower), well below the errors of the measured group velocities.

## Cycle counts on paths through strong anomalies

Cycle counts depend on the reference being within `disp.reference_error` of the pair's velocity at the anchoring frequency. On a pair that crosses a strong anomaly this can fail (the class "reference too far off" of [section 9](9_accuracy.md)), and a count off by one gives a relative velocity error of about one wavelength divided by the path length, of the same size as the real lateral variation. The phase-curve diagnostic and spatial consistency check ([section 5](5_dispersion.md)) may then have difficulty distinguishing the error from structure. A 3-D model as reference ([section 4](4_reference.md)) helped on an areal array, but on a line it raised the share of wrong values in this class from about 5 % to 60 %.

## What the error does not contain

The jackknife standard deviation quantifies repeatability over temporal sub-stacks. Systematic errors due to reference, cycle selection and directional noise require separate assessment ([section 5](5_dispersion.md)).

It leaves out errors of the cycle count: every sub-stack is read on the cycle of the full stack. It also leaves out waves near the arrival that repeat every day. At high frequencies two wave packets of similar height can follow each other; if the group time moves from one to the other, the phase velocity drifts to another cycle over the next frequencies, and neither the error nor the SNR, whose noise is taken from the late part of the correlation, shows it. To look for such values, run `swant disp` on two parts of the dates and compare; parts that agree can still share the same error.

## Group velocity and filter width

Group velocity depends on filter bandwidth. A wide band mixes arrivals at neighbouring frequencies where dispersion changes rapidly. Narrowing the band reduces time resolution and can make nearby arrivals harder to separate.

## Lateral resolution at depth

Lateral resolution coarsens with depth: the periods that sense a deeper layer have longer wavelengths (fundamental-mode Rayleigh waves have strong depth sensitivity near a third of a wavelength; Fang et al. 2015), fewer paths and overlapping depth kernels. A checkerboard smaller than about one such wavelength therefore comes back at depth with a small slope even where its pattern is still recognized. In comparisons on the deep synthetic examples, the original DSurfTomo recovers similar or smaller amplitudes at comparable travel-time misfit, consistent with limited depth sensitivity. With few scored nodes and noisy travel times on a line, the four-phase mean and range help assess recovery stability. For interpretation using path coverage, checkerboard size and line-array statistics see [tutorial section 5](../tutorial/5_resolution.md).

## The shallowest part

Near-surface resolution is primarily an average over a depth interval. Above about λ_min/3 to λ_min/2, λ_min the shortest wavelength inverted (logged by `swant inv`; Foti et al. 2018; Cox & Teague 2016; Garofalo et al. 2016), the dispersion constrains the mean Vs there but not its gradient, and the smoothing of the 1-D starting model (first differences of ln Vs) and the reflected end of the 3-D vertical smoothing give that part a nearly uniform velocity. Where the true velocity rises steeply from the surface, the surface node comes out too fast: by 19–30 % on synthetic models with such gradients, while their shortest-period velocities change by less than the noise.

Read the nodes above λ_min/3 as the average of that layer; independent near-surface information (active-source surveys, boreholes) can be given with `inv.start_model_file`.
