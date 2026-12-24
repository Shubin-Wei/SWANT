# 5b. Love waves (`data.wave: love`)

[中文](5b_love_waves.zh.md) | English

**What it does.** Two horizontal channels are turned to the direction transverse to each path, where Love waves move the ground, and measured like the vertical component. The turning needs the true azimuth of every channel.

**How to tell a good result.** The checks are those of Rayleigh waves, on the Love figures. Two things do not show in them: a wrong azimuth, and Rayleigh waves left in the transverse component on short paths. `swant orient` finds the stations whose azimuth disagrees with the others ([below](#checking-the-azimuths-swant-orient)).

## What differs from Rayleigh waves

Love waves move the ground horizontally across their direction of travel, so they are measured on the transverse components of two horizontal channels. All steps not named here are those of [section 2](2_cleaning.md) to [section 5](5_dispersion.md). One run measures one wave type; each has its own configuration and `output_dir`.

1. **North and east** (`swant clean`; `swant/horizontals.py`). The two channels of a station (`data.horizontal_channels`) must share location, sampling rate and channel code except its last letter. The azimuth of each channel comes from the first source that has it: the response files (`data.response`, StationXML, epoch by epoch), the SAC header `cmpaz`, or a code ending in `N` (0°) or `E` (90°). Codes ending in 1 and 2 give no direction, and clean stops, naming the stations, if no source does. `stations_used.csv` lists the azimuths of each station and their source, and the log warns of stations whose channel code is the only one: such instruments may not have been set to true north, and a compass gives magnetic north, off by the declination. North and east are solved from the two records, r = N cos a + E sin a for each azimuth a, so the channels need not be at right angles (they must be at least 30° apart). A sample counts only where both channels have data. An azimuth error of δ at one station multiplies the Love part of TT by about cos δ and adds Rayleigh energy.
2. **Whitening and correlation** (`swant cc`). Both components are divided by one spectrum: that of [section 3](3_correlation.md) with √(|N|² + |E|²) in place of |F|. The ratio of N and E carries the direction of motion, and whitening each alone would destroy it. Lin et al. (2008) divide both by the smoothed spectrum of the east component; √(|N|² + |E|²) does not change when the axes are turned, so neither does the result. Segment rejection is common to both components. NN, NE, EN and EE of every sub-stack are then rotated (Lin et al. 2008, eq. 1) to transverse–transverse (TT) and radial–radial (RR), with the azimuth of the geodesic at each station. One set of robust weights, from TT and RR together, applies to both. `stack.h5` holds TT as `ccf` and RR as `ccf_rr`; the figures of `2_cc` show TT.
3. **What the correlations contain.** For isotropic noise with power P_L of Love and P_R of Rayleigh waves (Aki 1957; Haney et al. 2012; Takagi & Nishida 2022)

```math
\begin{aligned}
\mathrm{TT} &\propto P_L\,[J_0-J_2](k_L r) + P_R\,[J_0+J_2](k_R r) \\
\mathrm{RR} &\propto P_R\,[J_0-J_2](k_R r) + P_L\,[J_0+J_2](k_L r)
\end{aligned}
```

   J₀ + J₂ = 2 J₁(x)/x decays faster than J₀ − J₂ = 2 J₁′(x) by a factor of 1/x. The Rayleigh part of TT is thus about 8 % of the Love part at 2 wavelengths and 4 % at 4 (equal powers), and not zero.
4. **F-J spectrum.** By the orthogonality of the Bessel functions of each order, the combination

```math
I(\omega,c) = \int\left[\mathrm{TT}\,J_1'(kr) + \mathrm{RR}\,\frac{J_1(kr)}{kr}\right] r\,\mathrm{d}r \propto P_L\,\frac{\delta(k-k_L)}{k}, \qquad k=\omega/c
```

   contains the Love waves only; the Rayleigh parts of TT and RR cancel (multicomponent F-J: Hu et al. 2020). TT alone keeps a broad Rayleigh contribution at velocities above the Rayleigh curve. On synthetic correlations of 50 stations the highest peak was off the true Love velocity by more than 5 % at none of the frequencies with TT and RR, and with TT alone at 0, 12 and 60 % of them for Rayleigh waves of 1, 4 and 16 times the power of the Love waves. With `mfj` the imaginary part of the causal spectra is added with the same combinations of Y₀ and Y₂ (Luo et al. 2022). The local references of a line use the same integral. `disp.reference: model` predicts Love waves of the model. It, or a curve, is required when TT correlations are read from files without RR ([section 3](3_correlation.md)).
5. **Two-station measurement**, on TT. The far-field phase of J₀ − J₂ is that of J₀, so π/4 in [step 5](5_dispersion.md#step-5-phase-travel-time) stays, but the next term is +7/(8kr) instead of −1/(8kr). The finite-distance correction therefore uses H₀⁽²⁾ − H₂⁽²⁾ = 2 H₁⁽²⁾′ in place of H₀⁽²⁾. Without it c would be low by 0.55 % at 2 wavelengths and 0.25 % at 3; Xie et al. (2023) describe this bias of horizontal components. The Rayleigh part of TT is not removed here: at 2 wavelengths it can shift c by up to about 0.6 % for equal powers, more where Rayleigh waves are stronger (synthetic correlations with 4 times the power of the Love waves: median error of c 0.8 % at 2–2.5 wavelengths, 0.6 % at 3–4, 0.24 % at 4–6). Raise `disp.min_wavelengths` to 4 where that matters.

## Not available for Love waves

`disp.direction_correction` is refused: with uneven noise the energy of Rayleigh waves crossing the path at an angle also enters TT, and TT alone cannot separate the two. `noise_direction.png` is not drawn: the transverse direction differs from pair to pair, and the TT correlations of an array do not form one beam.

## Checking the azimuths (`swant orient`)

```bash
swant orient -c my.yaml
```

Run it after `swant clean`; one day is enough. It writes `5_orientation/data/orientation.csv` and a figure, and changes nothing.

**Principle.** Write the horizontal motion as a complex number, u = n + ie. An instrument whose north channel points θ clockwise of the azimuth it was given records H = u e^(−iθ). Two stations much closer than a wavelength move alike, so the mean product of their records has the phase of the angle between them (Grigoli et al. 2012, who use this for neighbouring sensors):

```math
\langle \bar H_i H_j\rangle = e^{i(\theta_i-\theta_j)}\sum |a|^2\cos(\mathbf{k}\cdot\mathbf{d})
```

This holds for Love and Rayleigh waves alike, from any direction, and for either sense of the Rayleigh ellipse, because the horizontal motion of a plane wave is along one line. For waves from all sides the sum is J₀(kr), positive up to 0.38 wavelengths. SWANT uses the pairs within that distance in half-octave bands and solves for the angles of all stations together (the leading eigenvector, then repeated substitution). A record with its two channels exchanged, or one of them of the wrong sign, is a mirror image: the product without the conjugate is then the larger one. Applying this to the noise recorded by a whole array, with these weights and errors, is our own combination; we found no published test of it.

**Reading the result.** `turn_deg` is to be added to the azimuths given. `check` names what needs a look:

| `check` | Meaning |
|---|---|
| `turned` | off by more than 10° and more than twice its error; the neighbours are not |
| `turned like its neighbours` | a group of stations: one field party, or unlike ground or a local source of noise rather than the instrument |
| `reversed` | the channels are exchanged, or one of them has the wrong sign |
| `one channel weak or dead` | leave the station out |
| `too few stations near` | no answer |

Look at the field notes before changing an azimuth: put the corrected ones into a [StationXML file](../files.md#azimuths-without-responses) and run `swant clean` again. In panel (c) of the figure the products should follow J₀.

**Tests.** On simulated noise (49 stations, one in five turned by 15–180°, three reversed, one dead channel) all were found, with angle errors of 0.2–2.2° in the median and 3.6° at most, also with 90 % of the energy from one sector; one of 245 good instruments was listed as well. On two arrays with real noise (100 and 60 stations, one day), after adding known errors to the data, 517 of 520 turns of 15° or more and all 120 reversed instruments were listed, and none of 3200 good ones. Two days of the first array, processed separately, agree within 1.8° in the median and 5.8° at most; at 40 stations of the second whose azimuths are known from P waves of earthquakes the difference is 6° in the median and 11° rms, the errors of the P waves included.

**Limits.**

- A turn of the whole array, such as a forgotten magnetic declination, cannot be seen. One station of known azimuth, or P waves of earthquakes, are needed for that.
- It needs low frequencies, whose wavelengths exceed 2.6 times the distance to several neighbours. With `data.response` the records are filtered to the correlation band; lower `cc.fmin_hz` before `swant clean` if the errors are large.
- A source of noise inside the array turns the motion around itself. As strong as half of all other waves 3 km away, at all frequencies, it caused errors up to 10°; equally strong, the result was useless. Use other days, or a quieter part of the day, then.
