# Gallery

[中文](gallery.zh.md) | English

The figures come from the synthetic examples in the repository: four small ones on an array of 36 stations, and two full ones, an areal array of 100 stations and a line of 81 stations. The true answer is known, so each figure can show the result against it. How the data are made and how to run the examples is described in the [examples](../examples/README.md); the errors in numbers are in [methods section 9](accuracy.md).

Each of the two full examples has two parts. Part 1 goes from 48 hours of simulated records over a layered model to dispersion curves. Part 2 starts from correlations computed for a model with a basin, a fault zone and a buried pluton, and goes on to the 3-D inversion and the checkerboard.

## Small examples

Each runs in minutes; how, and what not to trust in them, is in the [examples](../examples/README.md).

![Quick example: correlations, phase velocities, true and recovered Vs](../examples/quick/figures/quick.png)

*Quick example, one day of records of 36 stations: (a) correlations, (b) phase velocities, (c–e) true and (f–h) recovered Vs perturbation.*

![Averaging kernels and the averaged true model](../examples/methods/resolution/figures/resolution.png)

*`swant resolution` on the quick example: (a, b, d, e) averaging kernels of two nodes, (c) the model at the cross beside the true model and the true model averaged with the kernels, (f) thickness and width of the kernels.*

![Love waves: measured against true velocities, recovery at each depth, true and recovered Vsh](../examples/methods/love/figures/love.png)

*Love waves on the same array: (a) measured against true phase velocity, (b) recovery at each depth, (c–e) true and (f–h) recovered Vsh perturbation.*

![Joint inversion: fit, Vsh/Vsv at depth, true and recovered Vsh/Vsv](../examples/methods/joint/figures/joint.png)

*`swant joint`: (a) misfit of each wave alone, with one Vs, and with Vsv and Vsh/Vsv; (b) Vsh/Vsv against depth; (c–e) true and (f–h) recovered Vsh/Vsv.*

## Areal array

![Noise sources, stations and structures of the areal example](../examples/workflows/areal/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1 and the disk they come from; (b) the stations on the structures of part 2.*

![Raw records of the areal example](../examples/workflows/areal/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the array, amplitude spectra.*

![Correlations of the areal example](../examples/workflows/areal/figures/3_correlations.png)

*Part 1 (`swant cc`): correlations against distance in two bands with the true group arrival, and empirical against theoretical waveforms at five distances (Pearson r).*

![Measured against true dispersion, areal example](../examples/workflows/areal/figures/4_dispersion.png)

*`swant disp`: (a, b) part 1, phase and group velocities of every pair and the true fundamental mode; (c, d) part 2, measured against true, every pair and frequency.*

![True and recovered model, areal example](../examples/workflows/areal/figures/5_inversion.png)

*Part 2 (`swant inv`, `swant checker`): true and recovered Vs perturbation at three depths (true outlines dashed; r and slope above each SWANT panel) and the recovered 2.5 km checkerboard at the same depths (input cells outlined).*

## Line

![Noise sources, stations and structures of the line example](../examples/workflows/line/figures/1_setup.png)

*(a) The noise sources of the first hour of part 1; (b) the stations on the structures of part 2.*

![Raw records of the line example](../examples/workflows/line/figures/2_raw_records.png)

*Part 1: 48 h of a raw record, 30 s of stations along the line, amplitude spectra.*

![Correlations of the line example](../examples/workflows/line/figures/3_correlations.png)

*Part 1: correlations against distance in two bands with the true group arrival, and empirical against theoretical waveforms at five distances.*

![Measured against true dispersion, line example](../examples/workflows/line/figures/4_dispersion.png)

*Measured against true velocities, as for the areal array.*

![True and recovered model, line example](../examples/workflows/line/figures/5_inversion.png)

*Part 2: true and recovered Vs perturbation in the section below the line, and the recovered checkerboard. The basin and the fault zone are recovered, the buried pluton is not ([methods section 8](limits.md#higher-modes)).*
