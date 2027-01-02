# Line of stations

[中文](line.zh.md) | English

This tutorial makes a section of the upper two kilometres below a line of 81 stations, 200 m apart. The line crosses the same ground as the [dense array](dense.md), so the result can again be compared with the true model. Steps that do not differ from the other tutorials are only listed here.

On 10 cores it takes 5 minutes to make the records and 7 minutes to reach the model.

## Records

```bash
swant example line -o line
```

The line is 16 km long and runs across the fault: first over the rock and the granite, then over the fault and the basin.

![Map of the stations](../figures/line/stations.svg)

*The 81 stations.*

## Configuration

```bash
swant init -o line.yaml --raw line/raw --stations line/stations.txt \
    --out line_output --array line --velocity 0.4 3.4
```

`--array line` makes three differences. Each part of the line has its own reference curve, the inversion assumes that the ground changes little across the line, and the results are drawn as sections.

Change two settings:

```yaml
inv:
  iterations: 50      # the inversion of this line needs 25
plots:
  relief: null        # the stations are invented
```

## Cleaning and cross-correlation

```bash
swant clean -c line.yaml
swant cc -c line.yaml
```

![Correlations against distance as an image](../figures/line/ccf_image.svg)

*Correlations averaged over narrow ranges of distance, 1–2 s.*

Compare the two sides of the image. A line only measures the velocity along itself, and the direction of the noise cannot be found from it. If one branch is much weaker, the noise comes mostly from one end of the line, and the velocities depend on few sources.

## Dispersion

```bash
swant disp -c line.yaml
```

For a line, `swant disp` computes an array spectrum for a window that moves along the line. Each pair is compared with the reference of its own part of the line.

![Local reference along the line, with spectra at six places](../figures/line/fj_reference_local.svg)

*Top: the reference phase velocity along the line at each frequency. Below: the spectra at six places, with the local reference (solid) and that of the whole line (dashed).*

Look at the small panels one by one: the solid curve should follow the slowest clear ridge. In this example it does so over the rock, from 0 to 8 km. Over the basin the ridges are weak above 0.8 Hz, and `log.txt` lists these places. There the reference is less certain than elsewhere.

![Dispersion curves of all pairs](../figures/line/dispersion.svg)

*Group velocity (left) and phase velocity (right) of all pairs. At short periods the curves form two groups, those over rock (fast) and those in the basin (slow).*

## Inversion

```bash
swant inv -c line.yaml
```

![Vs section along the line](../figures/line/sections.svg)

*Vs along the line.*

The end of the summary in `log.txt` tells whether the inversion has converged. If it reached the last iteration instead, raise `inv.iterations` and run the command again.

![Change of Vs relative to the starting model](../figures/line/sections_change.svg)

*Change of Vs relative to the starting model.*

## Comparison with the true model

![True model and result along the line](../figures/line/true_sections.svg)

*Vs along the line: the true model (top) and the result (bottom).*

The basin and its steep western side are in the right place. Between 0.1 and 1 km the result differs from the true model by 8–17 % (root mean square).

Below 1 km the result shows patches that are not in the true model; the clearest is the fast one below the basin at 10–13 km. Two causes act together:

- **Velocities that are too high at the edge of the basin.** Paths that cross it come out about 5 % too fast at 1.2–2 Hz, because the strong contrast bends the waves of the noise. The inversion puts part of this error below the basin.
- **Long waves.** The waves that reach 2 km depth are about 5 km long, as wide as the basin and the granite.

:::{warning}
Do not interpret a deep patch that is narrower than about one wavelength, in particular below a strong contrast near the surface.
:::

## Resolution and errors

```bash
swant checker -c line.yaml --size 2
swant resolution -c line.yaml --errors
```

![Checkerboard with cells of 2 km along the line](../figures/line/checker.svg)

*Input pattern (top) and recovered pattern (bottom). For a line the pattern also reverses with depth.*

Cells of 2 km are recovered between 0.2 and 2 km, and lost at 3 km. The test assumes correct measurements, so it does not show the patches described above.

![Standard deviation of Vs along the line](../figures/line/errors_sections.svg)

*Standard deviation of Vs.*

The standard deviation is mostly 10–20 %, several times that of the dense array, because all paths run in the same direction.

## Limits of a line

- Structures beside the line appear in the section, as if they were below it.
- The direction of the noise and sources beside the line cannot be found.
- Azimuthal anisotropy cannot be measured.

## Next

- [Anisotropy](anisotropy.md): Love waves and the direction of fast velocity.
- [Reference for parts of an array](../features/dispersion.md#reference-for-parts-of-an-array): the settings of the local reference.
