# Vs section along a line

[中文](line_section.zh.md) | English

This example makes a section of the upper two kilometres below a line of 81 stations, 200 m apart. The line crosses the ground of the [other example](basin_fault.md), so the result can again be compared with the true model. The steps and figures are explained in the [guide](../guide/data.md); this page gives what is different for a line.

On 10 cores it takes 4 minutes to make the records and 4 minutes to reach the model.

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
  iterations: 50      # the inversion of this line needs about 20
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

- **Over the rock and the granite (0–8.5 km)** it does, and lies within about 20 % of the true phase velocity. The differences are largest at 0.6–0.8 Hz, where the curve passes between two ridges.
- **Over the basin (9–12 km)** the ridge of the basin is narrow: 0.6–0.7 km/s above 1.2 Hz. The curve follows it at some places, such as 11.2 km. At others, such as 9.6, 10 and 10.8 km, it lies between this ridge and the faster ones, and is 30 % to several times too fast above 1 Hz.

`log.txt` lists 9.2–9.6, 10.4–10.8 and 11.2–12 km as places without a clear ridge, where nothing supports the reference, and warns that the reference disagrees with the measured group velocities, mostly at 0.9–1.8 Hz. Most measurements with a doubtful number of cycles are rejected there, so few paths cross the basin above 1.5 Hz. Those that are kept differ from the true model by less than 4 % (median at each frequency). With your own records, leave such frequencies out with `inv.band_hz` and see whether the result changes.

## Model and comparison

![True model and result along the line](../figures/line/true_sections.svg)

*Vs along the line: the true model (top) and the result (bottom).*

The true model is in `line/true_model.csv`, with the columns longitude, latitude, depth and Vs. This figure was drawn by a script of the website; that of the program is `line_output/4_inv/figures/sections.png`.

The basin, its steep western side and the top of the granite are in the right place. Between 0.1 and 1 km the result differs from the true model by 9–20 % (root mean square).

Below about 1.2 km the result shows patches that are not in the true model. The clearest are the fast one below the basin at 9.5–12 km, in places more than 40 % too fast, and the slow one inside the granite at 6–7 km. Two causes act together:

- **Few paths across the basin at high frequencies.** The velocity in the basin is poorly known, and its error is balanced by one of the opposite sign below.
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

Cells of 2 km are recovered between 0.3 and 2 km, and lost at 3 km. The test only shows what the paths can resolve, so the patches described above do not appear in it. The standard deviation is mostly 5–12 % outside the basin, with up to 30 % at 0.75–1.5 km depth, and 20–90 % inside above 0.75 km (median at each depth).

## Limits of a line

- Structures beside the line appear in the section, as if they were below it.
- The direction of the noise and sources beside the line cannot be found. If one branch of the correlations is much weaker, the noise comes mostly from one end of the line, and the velocities depend on few sources.
- Azimuthal anisotropy cannot be measured.
