# Troubleshooting

[中文](troubleshooting.zh.md) | English

What the program says, why, and what to do. `…` stands for the names and numbers of your run. A message appears on the screen and at the end of the `log.txt` of the step. If yours is not here, [open an issue](https://github.com/Shubin-Wei/SWANT/issues) with that log.

## Any step

### A setting is not known

```text
unknown key '…'
```

**Why.** A key of the configuration is misspelt or stands in the wrong section. The message proposes the nearest name.

**What to do.** Correct it. Every key is in [Parameters](parameters.md).

### An earlier step has to be run again

```text
… changed since `swant …` ran: … again
```

**Why.** You changed a setting or an input file that an earlier step had used, so its results no longer belong to the configuration.

**What to do.** Run the step that the message names, then the ones after it. Which setting belongs to which step: [reruns](commands.md#from-which-step-to-rerun).

### The figures could not be drawn

```text
the results are complete, the figures are not (…): `swant figures -c … --steps …` draws them without computing again
```

**Why.** The step wrote all its results, then drawing one or more figures failed, for example for want of memory or disk space. The other figures are drawn; the log names each one that is not (`not drawn`). The command ends with exit status 3.

**What to do.** Nothing has to be computed again, and the later steps can be run. The end of `log.txt` has the full error; remove the cause and run `swant figures -c my.yaml --steps` with the name of the step.

### The step before did not finish

```text
the last `swant …` did not finish (…): … again
```

**Why.** The step was stopped, or ended with an error, and its results may be incomplete.

**What to do.** Read the end of its `log.txt`, remove the cause, and run it again. `swant clean` and `swant cc` go on from the days already done.

### The folder is in use

```text
… is in use by another run: …. Wait until it ends, or stop it, and start again
```

**Why.** Another run writes this folder, or reads results that this step would replace.

**What to do.** Wait for it. The message gives its process number (PID); `ps -p PID` shows whether it is yours. More: [two runs at the same time](commands.md#two-runs-at-the-same-time).

### A worker process died

```text
a worker process died: …
```

**Why.** With `signal SIGKILL`, the system has most likely run out of memory and stopped it.

**What to do.** Check with `dmesg`. If so, set a smaller `cores` in the configuration, since every process holds its own data, and start the step again.

## `swant init` and `swant clean`

### The configuration exists already

```text
… exists: swant init writes a new file; give another name or remove it
```

**Why.** `swant init` never overwrites a configuration.

**What to do.** Give another name with `-o`, or edit the existing file by hand.

### The encoding of the station table

```text
… is not in UTF-8: save it again in that encoding (Excel: CSV UTF-8)
```

**Why.** The table is in another encoding, such as the one of plain CSV files of Excel in some languages.

**What to do.** In Excel save it as "CSV UTF-8 (comma delimited)", or run `iconv -f OLD -t UTF-8 old > new`.

### Records and station table do not match

```text
fewer than two stations of the table have … records
```

**Why.** The network or station codes of the table differ from those in the record headers, or the channel pattern fits none of them. The message lists the channels found.

**What to do.** Compare the codes with `python -c "import obspy; print(obspy.read('FILE', headonly=True))"`. Correct the table, or `data.channel` (`--channel` of `swant init`).

### No two stations recorded together

```text
no two stations recorded together for 3 hours
```

**Why.** The stations were moved from place to place, or a clock is wrong.

**What to do.** Look at `start_utc` and `end_utc` in `1_clean/data/record_index.csv`. With a correct clock, the pairs need a longer common recording time.

### Too narrow a band

```text
the suggested band …-… Hz is too narrow
```

**Why.** The lowest frequency follows from the longest pair, the highest from the sampling rate. For a small array with a high fast velocity, or coarse records, nothing is left between them.

**What to do.** Give the velocities of your site with `--velocity SLOW FAST`: a lower fast end lowers the lower edge. Otherwise the array is too small for these records.

### The sampling rates do not fit

```text
sampling rates not a whole multiple of clean.fs_hz = … Hz (swant clean only decimates): …
```

**Why.** SWANT takes every n-th sample after a low-pass filter and does not interpolate.

**What to do.** Set a `clean.fs_hz` that divides all raw rates (from 200 and 250 Hz records: 50, 25 or 10), or leave the stations named out with `data.exclude_stations`.

### Overlapping records differ

```text
… conflicting overlaps …
```

**Why.** Two files hold different samples for the same time, for example of two instruments under one name.

**What to do.** Compare the files of that station and day, and remove the wrong one from the data folder. Without that the time is treated as a gap.

### The direction of horizontal channels is missing

```text
the direction of these horizontal channels is not known: …
```

**Why.** Channels ending in 1 and 2 do not say where they point.

**What to do.** Give the azimuths in a StationXML file ([how to write one](files.md#azimuths-without-responses)) and name it in `data.response`.

## `swant cc`

### Segments too short for the lag

```text
cc.segment_s … s is not longer than 2 x cc.maxlag_s
```

**Why.** The correlation of a segment holds lags up to half its length.

**What to do.** Increase `cc.segment_s` or reduce `cc.maxlag_s`. `swant init` takes 2.5 times the lag ([rules](init_rules.md#lag-and-segment-length)).

### The band is above the sampling limit

```text
cc.fmax_hz … Hz is above 0.4 x … = … Hz
```

**Why.** The filter before decimation cuts these frequencies.

**What to do.** Lower `cc.fmax_hz`, or raise `clean.fs_hz` and run `swant clean` again.

### Narrow spectral lines

```text
WARNING: … narrowband spectral line(s) detected in the unnotched stack; inspect data/spectral_lines.csv
```

**Why.** Machines or electronics record at fixed frequencies. In the correlations they look like stripes that repeat over all lags.

**What to do.** The log names each line. If they disturb the correlations at the periods of interest, copy the list `[centre, half-width]` from the log into `cc.notch_hz` and run `swant cc` again.

### The phase convention does not fit

```text
WARNING: correlations.convention is … but the data look like …
```

**Why.** Only with correlations from other programs: the files seem to hold something else than you stated.

**What to do.** Check how the files were made, correct `correlations.convention` and run `swant cc` again ([more](features/data.md#existing-correlations)).

## `swant disp`

### Too few sub-stacks

```text
… sub-stacks: the jackknife needs at least 3
```

**Why.** The error of a velocity comes from comparing at least three parts of the recording time.

**What to do.** Set a shorter `cc.substack_hours` (a divisor of 24) and run `swant cc` again. With very short records, `disp.max_jackknife_rel: null` measures without errors.

### No reference curve from the F-J spectrum

```text
the F-J spectrum gave … picks; at least 3 are needed for a reference curve
```

**Why.** No ridge is visible in the velocity range and band given.

**What to do.** Look at the [correlations against distance](tutorials/regional.md#cross-correlation): without arrivals there, more days or another band are needed. With arrivals, widen `data.velocity_range_kms` or `disp.fj_band_hz`, or [give a reference](features/dispersion.md#reference-curve).

### The reference rises with frequency

```text
WARNING: the reference phase velocity rises with frequency at …
```

**Why.** Phase velocities of real ground rarely do this. The picks usually follow scattered peaks where the ridge is not clear, or change to a higher mode.

**What to do.** Look at the [F-J spectrum](features/dispersion.md#reference-curve). Limit `disp.fj_band_hz` to the clear ridge, or put [guide points](features/dispersion.md#reference-curve) on it. Above the last frequency with a ridge the number of cycles is not known: do not measure there.

### The reference and the group velocities disagree

```text
WARNING: …; more than allowed at …, where the reference may be on another mode or off the ridge
```

**Why.** The measured group velocities give a phase-velocity curve of another shape than the reference.

**What to do.** `3_disp/data/reference_check.csv` holds both curves. Look at the ridge of the F-J spectrum at the frequencies named: does the reference still follow it? ([Method](manual/4_array_spectrum.md))

### Aliasing on a line

```text
WARNING: stations … km apart along the line: the F-J spectrum is spatially aliased above
```

**Why.** Above this frequency half a wavelength is shorter than the station spacing, and false ridges appear beside the true one.

**What to do.** If the black curve leaves the true ridge there, set the upper end of `disp.fj_band_hz` below this frequency.

### The two lag sides differ

```text
WARNING: the positive and the negative lags differ by a quarter of a cycle or more for over …
```

**Why.** On one side other waves are as strong as the direct wave, or the direct wave is missing.

**What to do.** Areal array: look at `noise_direction.png`; noise from one direction explains the second case. For the first, [look for sources near the array](features/correlation.md#noise-sources-near-the-array). Line of stations: compare the two branches of `ccf_image.png`; a much weaker one explains the second case.

In both cases `inv.band_hz` leaves the frequencies out. If the sums over two legs (`two_leg_check.csv`) differ by half a cycle for few values only, you can keep them at first and look at the residuals of the inversion ([background](limits.md#errors-of-the-velocities)).

## `swant inv` and the steps after it

### Too few periods or pairs

```text
only … periods of the inversion grid have … pairs: too few for a 1-D model
```

**Why.** After quality control too few velocities are left in `inv.band_hz`. The inversion takes only about every fifth measured frequency (1, 1.5, 2, 3, 4, 5, 7.5 × 10^k Hz and the ends of the band), so a curve with many points can still give it one or two. The rest of the message lists the pairs at the frequencies considered.

**What to do.** Look in `3_disp/log.txt` for the main reason of rejection ([what each one means](files.md#why-a-value-was-rejected)), and widen `inv.band_hz` if it cuts good values. `inv.data: both` adds the other velocity.

### The inversion has not converged

```text
NOT CONVERGED: …
```

**Why.** The rest of the line says why: all iterations were used, no further update lowered the objective, or the bounds of Vs leave no update that would.

**What to do.** All iterations used: raise `inv.iterations`. The bounds: widen `inv.vs_min_kms` and `inv.vs_max_kms`. No update lowers it: look for periods that stay badly fitted in `residuals.png` ([how the iterations end](manual/6_inversion.md)).

### The checkerboard cells are too small

```text
swant checker --size … km: at least twice the grid spacing of swant inv
```

**Why.** Smaller cells cannot be drawn on the nodes of the model.

**What to do.** Take a larger `--size`; the spacing is in the message and in `4_inv/log.txt`.

### Maps without relief

```text
relief … not available (…): … drawn without relief
```

**Why.** GMT could not load the elevation data, usually because the computer has no internet access. Nothing else is affected.

**What to do.** Name a grid file in `plots.relief`, or set it to `null`; then `swant figures -c my.yaml` draws the maps again.
