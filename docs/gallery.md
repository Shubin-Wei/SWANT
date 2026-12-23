# Gallery

[中文](gallery.zh.md) | English

The figures come from two synthetic examples in the repository, an areal array of 100 stations and a line of 81 stations. The true answer is known, so each figure can show the result against it. How the data are made and how to run the examples is described in the [examples](../examples/README.md); the errors in numbers are in [methods section 9](methods/9_accuracy.md).

Each example has two parts. Part 1 goes from 48 hours of simulated records over a layered model to dispersion curves. Part 2 starts from correlations computed for a model with a basin, a fault zone and a buried pluton, and goes on to the 3-D inversion and the checkerboard.

## Areal array

![Noise sources, stations and structures of the areal example](../examples/areal/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1 and the disk they come from; (b) the stations on the structures of part 2.*

![Raw records of the areal example](../examples/areal/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the array, amplitude spectra.*

![Correlations of the areal example](../examples/areal/figures/3_correlations.png)

*Part 1 (`swant cc`): correlations against distance in two bands with the true group arrival, and empirical against theoretical waveforms at five distances (Pearson r).*

![Measured against true dispersion, areal example](../examples/areal/figures/4_dispersion.png)

*`swant disp`: measured phase and group velocities against the truth. Part 1 shows the median over the pairs, the F-J reference and the band where the first higher mode is at least as strong as the fundamental (`L1`); part 2 compares every pair and frequency with the truth (±10 % lines).*

![True and recovered model, areal example](../examples/areal/figures/5_inversion.png)

*Part 2 (`swant inv`, `swant checker`): true and recovered Vs perturbation at three depths (true outlines dashed; r and slope above each SWANT panel) and the recovered 2.5 km checkerboard at the same depths (input cells outlined).*

## Line

![Noise sources, stations and structures of the line example](../examples/line/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1; (b) the stations on the structures of part 2.*

![Raw records of the line example](../examples/line/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the line, amplitude spectra.*

![Correlations of the line example](../examples/line/figures/3_correlations.png)

*Part 1: correlations against distance in two bands with the true group arrival, and empirical against theoretical waveforms at five distances.*

![Measured against true dispersion, line example](../examples/line/figures/4_dispersion.png)

*Measured against true velocities, as for the areal array.*

![True and recovered model, line example](../examples/line/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation in the section below the line, and the recovered checkerboard. The basin and the fault zone are recovered, the buried pluton is not ([methods section 8](methods/8_limits.md#higher-modes)).*
