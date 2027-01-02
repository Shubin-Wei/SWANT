# Input and output files

[中文](files.zh.md) | English

## Input files

### Station table

Required columns are `station longitude latitude` (degrees); `network` and `elevation` (metres) are optional. When network is omitted, the station code must occur in only one network in the recordings. For relocated instruments add `start` and `end` columns (UTC date or ISO date-time), one row per location with nonoverlapping epochs. Leave open ends empty; use CSV or tab-separated rows to preserve empty fields. Repeated codes become `NET.STA@1`, `@2`, etc. in time order.

### Azimuths without responses

Measured azimuths of the horizontal channels go into a StationXML file named in `data.response`, the format that also ObsPy and MSNoise take them from. It needs no response: SWANT then uses the directions and leaves the records as they are. The file must hold every channel used, with its location code. Azimuths are degrees clockwise from true north: add the magnetic declination (east positive) to compass readings. From a table (set the channel codes and the location code `""` to those of the records):

```python
import csv
from obspy.core.inventory import Channel, Inventory, Network, Station

stations = []
for r in csv.DictReader(open("azimuths.csv")):  # network,station,longitude,latitude,azimuth (of the N channel)
    place = dict(latitude=float(r["latitude"]), longitude=float(r["longitude"]), elevation=0.0)
    channels = [
        Channel(code, "", depth=0.0, azimuth=(float(r["azimuth"]) + turn) % 360, dip=0.0, **place)
        for code, turn in (("DPN", 0), ("DPE", 90))
    ]
    stations.append((r["network"], Station(r["station"], channels=channels, **place)))
networks = [Network(n, [s for m, s in stations if m == n]) for n in sorted({n for n, _ in stations})]
Inventory(networks).write("azimuths.xml", format="STATIONXML")
```

### Correlations computed elsewhere

Only for [correlations read from files](features/data.md#existing-correlations) (`correlations.folder`). What the files need:

- One file per pair and one component per folder. Copies of a pair count once; two different correlations of one pair stop the step.
- `evla evlo stla stlo`: a station is recognised by its position in `data.station_file`, within a tenth of the distance to its nearest neighbour; names in the header are not used. Files of stations not in the table are left out and counted in the log. Keep all stations of the files in the table and name those not wanted in `data.exclude_stations`: with few stations in the table this distance is large, and a missing station could be taken for its neighbour.
- `b`: the lag of the first sample (counted from `o` when that is set), with a sample at lag 0. `b` < 0: two-sided; `b` = 0: one-sided or folded, used for both branches; `stack.h5` then has the attribute `one_sided`, and `side_gap` in `measurements.h5`, the difference between the two lag sides, is NaN. Such files do not tell a direction from the opposite one: `disp.direction_correction` refuses them, and `swant sources` finds places near the array but leaves `plane_azimuth_deg`, the direction of the distant noise, empty in `bands.csv`.
- One sampling rate. The shortest file limits `cc.maxlag_s`.

NoisePy and ANCC files have this header. MSNoise exports have neither positions nor names in the header: set the four positions and `b` first, e.g. with ObsPy's `SACTrace`.

### Reference files for `swant disp`

- 1-D model (`disp.reference: model`): two columns, depth km and Vs km/s; depths start at zero and increase strictly, and Vs is positive. Comma or whitespace separated, with an optional header.
- 3-D model: a copy of swant inv's `vs_model.csv`; each pair uses the inverse of the mean phase slowness along its straight path (Levshin & Ritzwoller 2001). Both model forward calculations use `inv.vp_vs_ratio` ([manual](manual/4_array_spectrum.md)).
- Curve (`disp.reference: file`): two whitespace-separated columns, frequency Hz and phase velocity km/s, at least two rows, distinct positive frequencies and positive velocities; use `#` for comments. Interpolation is linear in ln f and ln c between endpoints without extrapolation. Manual F-J picks can be saved in this format.

With guide points, the log reports for each point the row of the spectrum it was moved to, the velocity of the peak, the shift and the number of candidates. The last guide in a row takes precedence; the log marks overridden guides and those outside `disp.fj_band_hz`, which are not used.

## Output files

Every step writes one folder with the same four parts:

```text
output/<step>/figures/     figures, each as PNG and PDF
output/<step>/params.yaml  settings, derived values and their rules
output/<step>/log.txt      progress, warnings and summaries
output/<step>/data/        results:
  1_clean             days/*.h5, psd/*.h5, spectra.csv, station_noise.csv, stations_used.csv, availability.csv,
                      record_index.csv, input_files.csv
  2_cc                stack.h5, days/*.h5, spectrum.csv, spectral_lines.csv, station_days.csv
  3_disp              dispersion.csv, measurements.h5, reference.csv, reference_check.csv,
                      median_vs_reference.csv, two_leg_check.csv, rejections.csv, fj.h5
  4_inv               vs_model.csv, vs_model.nc, start_model.csv, start_fit.csv, residuals.csv, dsurftomo/
  5_orientation       orientation.csv, bands.csv, products.h5
  5_clock             clocks.csv, stations.csv, bands.csv
  5_sources           bands.csv, sources.csv, affected_paths.csv, maps.h5
  5_maps              maps.csv, fit.csv, stations.csv
  5_twostep           vs_model.csv, vs_model.nc, start_model.csv, start_fit.csv, point_residuals.csv, stations.csv
  5_lcurve            lcurve.csv
  5_starts            starts.csv, fits.csv
  5_resolution        resolution.csv, depth_kernels.csv, centre_kernels.h5
  5_checker_<size>km[_waves]  model.csv, recovery.csv
  5_checker_only_<box>, 5_checker_without_<box>  model.csv, recovery.csv, box.csv
  5_azimuthal         model.csv, model.nc, depths.csv, period_maps.csv, residuals.csv, noise.csv,
                      start_model.csv, start_fit.csv, dsurftomo/
  5_joint             vs_model.csv, vs_model.nc, anisotropic_model.csv, anisotropic_model.nc, fit.csv
  5_checker_joint_<size>km  recovery.csv, model_<case>.csv
```

With a model/file reference, `3_disp/data/reference_input_*` stores a copy of the input, and with `disp.higher_mode_model`, `3_disp/data/higher_mode_input_*` a copy of that model. `2_cc/data/phase_convention.csv` is written when the correlations are read from files. With `--flip-depth`, the checkerboard folder gains a `_flip<depth>km` suffix, several depths joined by `-`. Main arrays are HDF5 and tables are CSV; `swant export-sac` exports the stacked correlations. `4_inv/data/dsurftomo/` is a DSurfTomo-format project.

### `1_clean`

`record_index.csv` lists the records found. Its columns `start` and `end` are Unix seconds; further columns give the same times as UTC strings. `availability.csv` gives the hours of valid data per station and day.

`station_noise.csv` has one row per matched station: valid data hours, hours with a noise spectrum, the median of daily noise levels (dB over the correlation band), its difference from the array median, and the robust daily scatter (1.4826 times the median absolute deviation in dB, blank for fewer than two days). The log lists up to five stations more than three robust standard deviations from the array median. No stations are automatically excluded.

### `2_cc`

`station_days.csv` compares the correlations of each station on each day with the stack of its other days, in the window of the surface waves: `similarity` is the median over the pairs, 1 for the same waveform. Nothing is left out. A low value can mean a moved station, a stopped sensor, a clock error or changing local noise ([how to use it](features/data.md#days-with-faulty-records)). The file is not written for correlations read from files or for fewer than two days. A station moved by much less than a wavelength, or moved for most of the time, does not stand out.

### `3_disp`

`two_leg_check.csv` has one row per frequency: the difference, in cycles, between the phase travel time of a pair and the sum over a station between them (within 1° of the line seen from both ends). `values` is the number of accepted velocities, `checked` how many have such a station; the last three columns are empty below ten. `half_cycle_percent` is the share that differs by half a cycle or more ([method](manual/4_array_spectrum.md)).

`fj.h5` holds the spectrum and the picks of the reference curve. With references along a line or in parts of an areal array, the group `local/` holds the same for each position, with the length of the window.

### `4_inv`

Grid dimensions in the log (latitude × longitude) include the fixed outer ring. `vs_model.csv` contains interior horizontal nodes at each depth (a logged 38 × 38 grid yields 36 × 36 rows per depth); the last depth is the fixed half-space. `vs_kms` is Vsh after an inversion of Love waves.

The same model is in `vs_model.nc` (NetCDF), with the axes `depth`, `latitude` and `longitude`:

```python
import xarray as xr

model = xr.open_dataset("output/4_inv/data/vs_model.nc")
print(model["vs"].sel(depth=1.0, method="nearest"))
```

GMT takes one depth by its number, counted from 0: `gmt grdimage "vs_model.nc?vs[1]" …`. `swant twostep`, `swant joint` and `swant azimuthal` write NetCDF files of the same form.

### `5_maps`

`maps.csv` has one row per period and node. `sigma_kms` is the random error of the velocity from the scatter of the travel times, estimated with whole stations and pairs; it does not contain the bias of the smoothing, so the true error is larger.

### `5_twostep`

`vs_model.csv` has the columns of `4_inv`. Nodes that are not inverted, outside the array or with fewer than three periods, have `nan` for Vs and a DWS of 0. `point_residuals.csv` gives the fit at each node.

### `5_azimuthal`

`model.csv` and `model.nc` hold Vsv, the strength of the anisotropy (half the peak-to-peak variation of the phase velocity, in percent) and the fast direction (degrees clockwise from north, 0–180). `noise.csv` holds the strength that the inversion gives for data without anisotropy, `depths.csv` the comparison of the two at each depth, and `period_maps.csv` the phase velocity and the anisotropy of each period.

### `5_checker_only`, `5_checker_without`

`box.csv` gives the box, the number of its nodes, of those with data, and the mean change of Vs over the latter in the true and in the recovered model.

### `5_resolution`

One row of `resolution.csv` is one node; with `--errors` it also has `sd_percent`, the standard deviation of Vs, and its parts. How to read the figures: [Averaging kernels](features/tests.md#averaging-kernels-and-errors).

### `5_joint`

Results in `5_joint/data`: `vs_model.csv` (one Vs), `anisotropic_model.csv` (Vsv, Vsh, Vsh/Vsv, the Voigt mean √((2 Vsv² + Vsh²)/3) and the anisotropy in percent, 200 (Vsh − Vsv)/(Vsh + Vsv)), both with the DWS of each wave (`dws_*`, 0: the wave has no data at the node), the second also with the share of Vsh/Vsv that comes back and the depths it comes from (`ratio_*`, [manual](manual/6_inversion.md)), and `fit.csv` (per wave and period: `rms_*` and `mean_*` of the relative travel-time residuals, predicted − observed, in percent, `ratio_*` their weighted mean square relative to the wave inverted alone).

### Why a value was rejected

`3_disp/log.txt` counts the reasons for which values were rejected. A value can have several reasons and is then counted under each.

| Reason | Meaning |
|---|---|
| `no_data` | The pair has no correlation |
| `no_reference` | No reference curve at this frequency (e.g. outside `disp.fj_band_hz`) |
| `path_short` | The path is shorter than `disp.min_wavelengths` (c) or `disp.group_min_wavelengths` (U) wavelengths (reference and measured c for phase; reference c for group) |
| `no_arrival` | No arrival in the group-velocity window, or an instantaneous frequency too far from the filter centre |
| `snr` | SNR below `disp.snr_min` |
| `cycle_ambiguous` | At the frequency where the cycle count is set, the path exceeds 1/(2 `disp.reference_error`) wavelengths or the group velocity departs from the reference by more than `disp.group_window` |
| `phase_slip` | The phase tracking departs from the prediction by more than `disp.slip_cycles` cycles, or the group velocity implied by the phase velocities disagrees with the measured one |
| `jackknife` | Relative jackknife standard deviation above `disp.max_jackknife_rel`, or unavailable uncertainty |
| `short_run` | The contiguous run is shorter than `disp.min_points` frequencies |
| `not_longest_run` | The pair has a longer accepted run (one run per pair and velocity kind) |
| `tomographic_residual` | Phase travel time inconsistent with a smooth coarse-grid slowness map ([manual](manual/5_dispersion.md)) |
| `source_direction` | Bias by the noise direction undetermined on this path (`disp.direction_correction`; [manual](manual/5_dispersion.md)) |

`measurements.h5` stores measurements of all pairs and frequencies, with bit masks `reason` (phase) and `reason_u` (group). `reason_names` converts each mask to names; acceptance requires a zero mask and finite velocity. Rejected values are retained, with NaN where a value could not be measured. For a pair-wise query, substitute actual station names and order from the HDF5 `sta1` and `sta2` arrays:

```python
import h5py
from swant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.S001", "SY.S012"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

### Existing station-pair dispersion

CSV headers: `sta1,sta2,period_s,c_kms` (or `frequency_hz`, `u_kms`). Optional `sigma_kms,u_sigma_kms,snr`; blank means missing. Coordinates and distances are taken from the station table. DSurfTomo data use source headers `# lat lon period_index wave kind` and receiver rows `lat lon velocity`; wave 2 Rayleigh, 1 Love; kind 0 phase, 1 group. Indices start at 1 in the corresponding period vector. In a merged run, `3_disp/data/measured_dispersion.csv` and `imported_dispersion.csv` retain the two input sets. The optional numeric columns `external_c,external_u` of dispersion.csv mark explicitly supplied periods for inversion. Import-only runs also write `stations_used.csv` and do not produce a waveform reference or measurement files.
