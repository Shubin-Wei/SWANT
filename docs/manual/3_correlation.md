# 3. Cross-correlation and noise sources

[中文](3_correlation.zh.md) | English

The same noise passes two stations at different times. Cross-correlation finds this delay. Averaged over days and over all directions, it gives the wave that would travel from one station to the other if one of them were a source. `swant cc` computes this correlation for every pair of stations.

## From noise to a wave between two stations

For records u<sub>A</sub> and u<sub>B</sub> of the stations A and B, the cross-correlation at the lag time τ is

```math
C_{AB}(\tau) = \int u_A(t)\,u_B(t+\tau)\,\mathrm{d}t
```

It is large when B repeats after the time τ what A recorded. A positive lag means that the wave passed A first.

![Correlation for sources in each direction, and their sum](../figures/manual/source_directions.svg)

*Two stations 6 km apart, noise of 0.5–1.5 Hz. (a) Correlation for a source in one direction, for directions from 0° (in line, beyond A) to 180° (in line, beyond B). (b) Sum over all directions.*

Each row of (a) is the correlation for one source direction. A source in line with the stations gives the full travel time between them. A source to the side (90°) reaches both at once and gives a lag of zero. In the sum (b) the sources near the line add up, because their delays are almost the same there: these are the *stationary-phase zones*. The contributions of the other directions cancel. Two waves remain, one for each direction of travel.

When the noise comes evenly from all sides, the time derivative of the correlation is proportional to the Green's function G, the response at one station to an impulse at the other ([Snieder 2004](https://doi.org/10.1103/PhysRevE.69.046610); [Wapenaar et al. 2010](https://doi.org/10.1190/1.3457445)):

```math
\frac{\mathrm{d}C_{AB}(\tau)}{\mathrm{d}\tau} \propto -G_{AB}(\tau) + G_{AB}(-\tau)
```

For one surface-wave mode of phase velocity c, the spectrum of the correlation at the distance r is a Bessel function (Aki 1957; [Tsai & Moschetti 2010](https://doi.org/10.1111/j.1365-246X.2010.04633.x)):

```math
C(r,\omega) \propto J_0\!\left(\frac{\omega r}{c(\omega)}\right) \approx \sqrt{\frac{2}{\pi k r}}\,\cos\!\left(k r-\frac{\pi}{4}\right), \qquad k=\frac{\omega}{c}
```

The next two pages rest on this relation. The array spectrum uses the left form, the measurement of single pairs the right one with its phase of π/4.

## Segments

Each day is cut into segments of `cc.segment_s` that overlap by half. Averaging many short overlapping segments gives a clear correlation sooner than one long record ([Seats et al. 2012](https://doi.org/10.1111/j.1365-246X.2011.05263.x)). A straight line is removed from every segment and its ends are tapered over 5 %.

A segment is left out when it has a gap, or when its peak exceeds 20 times the usual level of that station and day (`cc.max_over_std`; convention). The usual level is the median of the root-mean-square amplitudes of the segments. An earthquake or a passing truck is thus dropped without affecting the rest of the day.

## Whitening

Noise is much stronger at some frequencies than at others. Without correction the strongest frequency would decide the correlation. *Whitening* gives all frequencies a similar weight. With F(f) the spectrum of a segment and A(f) the running mean of |F| over 11 neighbouring frequencies, SWANT uses

```math
W(f) = \frac{F(f)}{\max\left(|F(f)|,\,A(f)\right)}
```

and the correlation of a segment is the product W<sub>A</sub>* W<sub>B</sub>, the asterisk marking the complex conjugate. Where the spectrum is above its running mean, only the phase is kept, which is the *cross-coherence*. Where it is weaker than its surroundings, it is divided by the running mean, so that the uncertain phase of weak frequencies counts less.

![Correlation with and without whitening](../figures/manual/xu2021_fig3.png)

*Ten minutes of noise at one pair of stations. (a) Cross-coherence, correlation after whitening and plain correlation; grey: arrival time of surface waves of 2.5–3.5 km/s. (b, c) Spectrograms of the first and the last. Figure 3 of [Xu et al. (2021)](https://doi.org/10.1093/gji/ggab260), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

In the figure the surface wave is clear with whitening and nearly lost without it. The spectrograms show why: with whitening the wave stands out over a wider band.

## Stack

The segments of one day are averaged to a *sub-stack* (`cc.substack_hours`), and the sub-stacks to one *stack* per pair. The sub-stacks are kept. They show whether the wave repeats from day to day, and [page 5](5_dispersion.md#errors-and-quality-control) derives the errors of the velocities from them.

The wave adds up in the stack and random noise does not. The signal-to-noise ratio grows with the square root of the recording time.

A disturbed day can still spoil the average. The *robust* stack, the default, compares every sub-stack with the stack. Let dᵢ be the root of the number of segments in sub-stack i times its distance from the stack, and d₀ the limit

```math
d_0 = \mathrm{median}(d) + 2\,\max\left(1.4826\,\mathrm{MAD}(d),\ 0.25\,\mathrm{median}(d)\right)
```

MAD is the median absolute deviation. A sub-stack with dᵢ > d₀ gets the weight (d₀/dᵢ)², all others 1. The stack is formed again with these weights, five times. The weight is one number per sub-stack, so the waveform itself is not altered. `cc.stack_method: linear` gives the plain mean.

## Noise direction

The relation above assumes noise from all sides. An array can check this. For a wave with the slowness vector **p** (length 1/c, pointing along the direction of travel), the correlations C<sub>ij</sub> of the stations at x<sub>i</sub> and x<sub>j</sub> add up to the *beam power* ([Ruigrok et al. 2017](https://doi.org/10.1007/s10950-016-9612-6))

```math
B(\mathbf{p},f) = \mathrm{Re}\sum_{ij} C_{ij}(f)\,\exp\left[i2\pi f\,\mathbf{p}\cdot(\mathbf{x}_j-\mathbf{x}_i)\right]
```

The figure of the noise direction shows B against the direction the waves come *from* and the slowness.

- **A ring** at the slowness of the surface waves, evenly filled, means noise from all sides.
- **A ring filled on one side** means that the noise comes mostly from there. How this acts on the velocities, and how to correct it, is on [page 5](5_dispersion.md#noise-from-one-side).
- **A spot near the centre** is a wave from below (a body wave) or a signal common to all stations.

Two waves can be told apart when their slownesses differ by about 1/(f × width of the array). A line of stations sees only the slowness along itself and has no such figure.

## Noise sources near the array

A pump, a wind farm or a road close to the stations sends waves that are not in line with most pairs. They arrive in the correlation at a wrong time.

![Correlations in the presence of one strong source](../figures/manual/schippkus2022_fig2.png)

*Correlations of the station at the white triangle with all others, at three lag times, 0.5–1 Hz. (a) Four weeks of data. (b) Model. Red cross: wind farm. Figure 2 of [Schippkus et al. (2022)](https://doi.org/10.26443/seismica.v1i1.195), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

One set of rings is centred on the station, as wanted. A second is centred on the wind farm. For a source at the distances D<sub>i</sub> and D<sub>j</sub> from two stations, it appears at the lag (D<sub>j</sub> − D<sub>i</sub>)/c, which is never longer than the travel time r/c between them.

`swant sources` searches for such a source with *matched-field processing*. For every point of a grid it compares the phases of the correlations with those a source at this point would give ([Corciulo et al. 2012](https://doi.org/10.1190/geo2011-0438.1); [Sergeant et al. 2020](https://doi.org/10.5194/tc-14-1139-2020)):

```math
B = \frac{\sum_{f}\sum_{ij}\mathrm{Re}\left[C_{ij}(f)\,e^{\,ik(D_j-D_i)}\right]}{\sum_{f}\sum_{ij}|C_{ij}(f)|}
```

B is 1 when a single source at this point explains everything. Distant noise also has a best point, so B alone does not prove a source. The best point is therefore compared with plane waves from far away, and the ratio of the two has to exceed the largest value in 99 synthetic data sets that contain distant noise only. These sets use your stations, frequencies and noise level.

The place of a source is known to about half a wavelength inside the array. Outside, the direction is well known and the distance less so. The figure draws the area where B exceeds one half of what a source would give. `affected_paths.csv` lists the pairs that receive the wave of the source more than a quarter of a period before the direct wave.

## Spectral lines

Machines that turn at a constant rate give narrow lines in the spectrum. The log lists the lines that rise above four times their surroundings, with a suggested width. A line inside the band can be removed with `cc.notch_hz`: the amplitude is set to zero around the line and returns smoothly to one on both sides. The notch also removes a part of the surface wave, so keep it narrow.

## Correlations computed elsewhere

Published data sets often contain correlations and not records. With `correlations.folder`, `swant cc` reads them from SAC files, and the later steps are the same: [Start from existing correlations](../gallery/existing_correlations.md).

Such files follow different conventions. Some hold C, some −C, dC/dt or −dC/dt, and these differ in phase by 180° or 90°. A phase error of 90° changes the velocity of a path of two wavelengths by 12 %. State the convention in `correlations.convention`; SWANT converts the files to C.

The data can confirm it. For all pairs of 2–7 wavelengths together, the sum

```math
S(c) = \sum_j e^{\,i\varphi_j}\,\frac{\overline{H(\omega r_j/c)}}{|H(\omega r_j/c)|}
```

is largest at the true phase velocity (φ<sub>j</sub>: phase of pair j; H = H₀⁽²⁾, the outgoing wave). The phase of S at this maximum is the phase that all files share: 0 for C, ±90° or 180° for the others. When it disagrees with your setting, the log warns.

## In the figures of the program

- **Correlations against distance.** Arrivals move away from zero lag as the distance grows, along straight lines. The two guide lines mark the fastest and the slowest velocity expected. The waves should lie between them.
- **Correlation through time.** The arrival stays at the same lag from day to day. A signal present on a few days only is a passing disturbance.
- **Noise direction and noise sources**, as described above.

How to run the step: [tutorial, correlation](../tutorial/correlate.md). Noise from one side and sources near the array have their own examples in the [gallery](../gallery/data.md).

## Literature

- A tutorial on interferometry: [Wapenaar et al. (2010)](https://doi.org/10.1190/1.3457445)
- Processing: [Bensen et al. (2007)](https://doi.org/10.1111/j.1365-246X.2007.03374.x); dense arrays at high frequency: [Xu et al. (2021)](https://doi.org/10.1093/gji/ggab260)
- Growth of the signal with time: [Sabra et al. (2005)](https://doi.org/10.1121/1.2109059)
- Robust stacks compared: [Yang et al. (2023)](https://doi.org/10.1093/gji/ggac410)
