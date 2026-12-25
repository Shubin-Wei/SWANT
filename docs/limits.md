# Limits

[中文](limits.zh.md) | English

What the method cannot do, or does only under conditions, with the size of the effect where it has been measured. The numbers come from the [synthetic tests](accuracy.md) unless stated otherwise. Where SWANT has a setting or a command for a limit, its page holds the details:

| What | How it shows | Page |
|---|---|---|
| Noise mostly from one side | phase velocities too fast on some paths, too slow on others | [Correct for noise from one side](howto/noise_direction.md#limits) |
| Noise sources inside or near the array | arrivals before the surface wave on some of the pairs | [Find noise sources near the array](howto/noise_sources.md#limits) |
| A higher mode as strong as the fundamental mode | phase velocities biased over part of the band | [below](#higher-modes); [Correct for the first higher mode](howto/higher_mode.md#limits) |
| Steep terrain | velocities too low | [Work in steep terrain](howto/topography.md#limits) |
| Attenuation | Vs from high frequencies too high relative to Vs from low ones | [Account for attenuation](howto/attenuation.md#limits) |
| Anomalies about as small as the wavelength | anomalies too weak; checkerboard and kernels look too good | [Image bodies about as small as the wavelength](howto/wave_travel_times.md) |
| Parts of the array on very different ground | few pairs with a velocity; no ridge that suits all | [Set or update the reference curve](howto/reference.md#how-to-run-it) |
| Radial anisotropy | values of Vsh/Vsv close to 1, or that change with the settings | [Invert Rayleigh and Love waves together](howto/joint_inversion.md#limits) |

The limits below have no page of their own.

## Higher modes

The method targets the fundamental Rayleigh mode; a higher mode of comparable amplitude mixes with its phase (synthetic results in [Accuracy on synthetic data](accuracy.md)). The two separate only over an aperture or path of about 2π / (k₀ − k₁), k₀ and k₁ their wavenumbers, 5–8 km at 0.8–1.1 Hz in the example model. A structure smaller than that, sensed at such frequencies, is recovered weakly or not at all on a line, and its signal can appear too deep (the line example shows a false high of about +13 % at 2 km below the pluton, which lies at 0.6–1.6 km; +8 % with the true dispersion).

Over sediments on hard rock the vertical records can change from one mode to the other: near the frequency where the two modes come closest, the F-J ridge follows the fundamental mode above and the first higher mode below, without a visible break. On open records of 227 stations over such a basin this happened at about 0.9 Hz. There a model made from Love waves alone predicted the change at the same frequency, and at 0.64 Hz the ridge was 26 % faster than the predicted fundamental mode (median over the array). A reference picked along such a ridge is on the wrong mode at low frequencies, and the deep part of the model with it. Love waves of the same records had one continuous ridge: where you have horizontal channels, compare the two.

A slow basin leaves a weak false low beneath it (−3 to −4 % below the −30 % basin of the areal example).

## Vp/Vs and density

By default Vp and density follow Brocher (2005). For very low Vs (0.25–0.4 km/s), Brocher's Vp/Vs is approximately 4.2–5.7. If the actual Vp/Vs is lower, predicted phase velocities and inferred Vs can be biased. For known dry shallow ground, a physically justified constant (e.g. 1.8) can be set with `inv.vp_vs_ratio`. It applies at all depths to the starting model, 3-D inversion, checkerboard and model references. Density continues to use the original Brocher Vp(Vs).

In borehole logs Vp scatters about its relation with Vs by a factor of 1.05–1.25 (one standard deviation; Nagashima & Kawase 2021), and their mean relation lies within 6 % of Brocher's at Vs 0.4–1 km/s. In layered models such a scatter changed the phase velocities at 0.5–5 Hz by 0.4–9 % and the inverted Vs by less than 3 % in the uppermost 0.2 km but by up to 26 % between 0.3 and 1.6 km: Vp matters most for the deep part. `swant resolution --errors` includes it ([section 7](methods/7_resolution.md#errors-of-vs-swant-resolution---errors)). A dry layer above a water table no deeper than 20 m changed the phase velocities by less than 1 %.

## Rays of group travel times

Group travel times are computed along rays in the group-velocity map. In theory the group time is the group slowness integrated along the phase ray (the ray of the phase-velocity map); the two differ where the two maps bend the rays differently, and only `inv.data: group` and `both` are affected. On the two synthetic structures the group times are within 0.15 % of the exact integral for 95 % of the pairs and periods (at most 0.44 %, in and around a basin 30 % slower), well below the errors of the measured group velocities.

## Cycle counts on paths through strong anomalies

Cycle counts depend on the reference being within `disp.reference_error` of the pair's velocity at the anchoring frequency. On a pair that crosses a strong anomaly this can fail (the class "reference too far off" of [Accuracy on synthetic data](accuracy.md)), and a count off by one gives a relative velocity error of about one wavelength divided by the path length, of the same size as the real lateral variation. The phase-curve diagnostic and spatial consistency check ([section 5](methods/5_dispersion.md)) may then have difficulty distinguishing the error from structure. A 3-D model as reference ([section 4](methods/4_reference.md)) helped on an areal array, but on a line it raised the share of wrong values in this class from about 5 % to 60 %.

## What the error does not contain

The jackknife standard deviation quantifies repeatability over temporal sub-stacks. Systematic errors due to reference, cycle selection and directional noise require separate assessment ([section 5](methods/5_dispersion.md)).

It leaves out errors of the cycle count: every sub-stack is read on the cycle of the full stack. It also leaves out waves near the arrival that repeat every day. At high frequencies two wave packets of similar height can follow each other; if the group time moves from one to the other, the phase velocity drifts to another cycle over the next frequencies, and neither the error nor the SNR, whose noise is taken from the late part of the correlation, shows it. To look for such values, run `swant disp` on two parts of the dates and compare; parts that agree can still share the same error.

The limit is in the correlation itself. A second wave that overlaps the direct one with ρ times its amplitude turns the phase by at most arcsin ρ, less than a quarter of a cycle, as long as ρ < 1; for ρ > 1 the phase read is that of the other wave, and the correlation of a single pair no longer tells which of the two is the direct one. On synthetic correlations with repeating extra waves (3.2–4.4 Hz, 12 % of the values half a cycle or more off), 87 % of the wrong values lie at or above the first frequency where ρ > 1. Isolating with predicted group-time curves, comparing the two lag sides and comparing the phase step with the group time all lost too many correct values for the wrong ones they removed.

Direct waves in even noise look the same at positive and negative lags; a wave from a source on one side does not. `swant disp` therefore warns of the frequencies where the two sides differ by a quarter of a cycle or more on over 10 % of the accepted values (50 % for unrelated sides; the 10 % is a convention; `side_gap` in `measurements.h5` holds the difference of every value). Noise from one direction, with no direct wave on the other side, raises the warning too (`noise_direction.png` of `swant cc`). The warning concerns the frequency, not single pairs, and extra waves that are equal on both sides do not raise it. What helps is other data: stations less than half a wavelength apart, which separate waves by direction, or a recording time without the source.

## Group velocity and filter width

Group velocity depends on filter bandwidth. A wide band mixes arrivals at neighbouring frequencies where dispersion changes rapidly. Narrowing the band reduces time resolution and can make nearby arrivals harder to separate.

## Lateral resolution at depth

Lateral resolution coarsens with depth: the periods that sense a deeper layer have longer wavelengths (fundamental-mode Rayleigh waves have strong depth sensitivity near a third of a wavelength; Fang et al. 2015), fewer paths and overlapping depth kernels. A checkerboard smaller than about one such wavelength therefore comes back at depth with a small slope even where its pattern is still recognized. In comparisons on the deep synthetic examples, the original DSurfTomo recovers similar or smaller amplitudes at comparable travel-time misfit, consistent with limited depth sensitivity. With few scored nodes and noisy travel times on a line, the four-phase mean and range help assess recovery stability. For interpretation using path coverage, checkerboard size and line-array statistics see [tutorial section 5](tutorial/5_resolution.md).

## The shallowest part

Near-surface resolution is primarily an average over a depth interval. Above about λ_min/3 to λ_min/2, λ_min the shortest wavelength inverted (logged by `swant inv`; Foti et al. 2018; Cox & Teague 2016; Garofalo et al. 2016), the dispersion constrains the mean Vs there but not its gradient, and the smoothing of the 1-D starting model (first differences of ln Vs) and the reflected end of the 3-D vertical smoothing give that part a nearly uniform velocity. Where the true velocity rises steeply from the surface, the surface node comes out too fast: by 19–30 % on synthetic models with such gradients, while their shortest-period velocities change by less than the noise.

Read the nodes above λ_min/3 as the average of that layer; independent near-surface information (active-source surveys, boreholes) can be given with `inv.start_model_file`.
