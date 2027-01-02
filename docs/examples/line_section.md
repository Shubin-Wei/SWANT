# Vs section along a line

[中文](line_section.zh.md) | English

This example makes a section of the upper two kilometres below a line of 81 stations, 200 m apart. The line crosses the ground of the [other example](basin_fault.md), so the result can again be compared with the true model. The steps and figures are explained in the [guide](../guide/data.md); this page gives what is different for a line.

On 10 cores it takes 5 minutes to make the records and 7 minutes to reach the model.

## Records and settings

```bash
swant example line -o line
swant init -o line.yaml --raw line/raw --stations line/stations.txt \
    --out line_output --array line --velocity 0.4 3.4
```

The line is 16 km long and runs across the fault: first over the rock and the granite, then over the fault and the basin.

![Map of the stations](../figures/line/stations.svg)

*The 81 stations.*

`--array line` makes three differences. Each part of the line has its own reference curve, the inversion assumes that the ground changes little across the line, and the results are drawn as sections. Change two settings and run the steps:

```yaml
inv:
  iterations: 50      # the inversion of this line needs 20-25
plots:
  relief: null        # the stations are invented
```

```bash
swant clean -c line.yaml
swant cc -c line.yaml
swant disp -c line.yaml
swant inv -c line.yaml
```

## Local reference curves

`swant disp` computes an array spectrum for a window that moves along the line. Each pair is compared with the reference of its own part of the line.

![Local reference along the line, with spectra at six places](../figures/line/fj_reference_local.svg)

*Top: the reference phase velocity along the line at each frequency. Below: the spectra at six places, with the local reference (solid) and that of the whole line (dashed).*

The solid curve should follow the ridge of the fundamental mode at each place:

- **Over the rock (0–8 km)** it does. At 6.4 km it changes to the faster branch between 0.6 and 0.9 Hz, because the granite lies below; the true phase velocity there is 2.5–2.6 km/s.
- **Over the basin (8–13 km)** the ridges are weak above 0.8 Hz and the reference is unreliable. The narrow, strong ridge at about 0.7 km/s above 1.1 Hz is the fundamental mode of the basin. At 9.6 km the solid curve misses it and is much too fast.

`log.txt` lists these places and warns that the reference disagrees with the measured group velocities, mostly above 1 Hz. The number of cycles may be wrong there. With your own records, leave these frequencies out with `inv.band_hz` and see whether the result changes.

## Model and comparison

![True model and result along the line](../figures/line/true_sections.svg)

*Vs along the line: the true model (top) and the result (bottom).*

The true model is in `line/true_model.csv`, with the columns longitude, latitude, depth and Vs. This figure was drawn by a script of the website; that of the program is `line_output/4_inv/figures/sections.png`.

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

Cells of 2 km are recovered between 0.2 and 2 km, and lost at 3 km. The test assumes correct measurements, so it does not show the patches described above. The standard deviation is mostly 10–20 %: the velocities of basin and rock differ by a factor of several, so travel times are far from linear in Vs.

## Limits of a line

- Structures beside the line appear in the section, as if they were below it.
- The direction of the noise and sources beside the line cannot be found. If one branch of the correlations is much weaker, the noise comes mostly from one end of the line, and the velocities depend on few sources.
- Azimuthal anisotropy cannot be measured.
