# Python functions

[中文](api.zh.md) | English

The commands with a configuration file are the main way to use SWANT ([guide](guide/data.md)). The twelve functions of `swant.api` are for scripts and notebooks: run a step, read its results as NumPy arrays, or measure and compute single curves. They call the code of the commands, so they give the same numbers.

| Function | What it does |
|---|---|
| `load_config(path)` | read and check a configuration file |
| `run(step, config, ...)` | run one step, as the command of that name |
| `redraw(config, steps=None)` | draw the figures of finished steps again, as `swant figures` |
| `read_correlations(source)` | stacked correlations of `swant cc` |
| `read_dispersion(source)` | accepted phase and group velocities of `swant disp` |
| `read_reference(source)` | reference curve of `swant disp` |
| `read_model(source, joint=False, azimuthal=False)` | 3-D model of `swant inv`, `swant twostep`, `swant joint` or `swant azimuthal` |
| `read_maps(source, velocity="phase", azimuthal=False)` | velocity maps of `swant maps` or `swant azimuthal` |
| `measure_dispersion(ccf, fs, distance, freqs, c_ref, ...)` | phase and group velocities of one station pair |
| `fj_spectrum(ccf, fs, distance, freqs, velocities, ...)` | F-J spectrum of a set of correlations |
| `phase_velocity(depth, vs, periods, ...)`, `group_velocity(...)` | Rayleigh or Love velocities of a 1-D model |

`help(api.read_model)` prints the full description of a function: every argument, unit and returned column. Units are km, s, Hz and km/s, coordinates are in degrees.

These functions keep their names, arguments and results between releases; a change is announced in the release notes. Every other function and module of the package is internal and may change at any time.

The examples below run one after the other in the folder of a configuration file `config.yaml`; the printed numbers are those of the example [Vs below a basin and a fault zone](examples/basin_fault.md).

## Configuration and steps

```python
import numpy as np
from swant import api

cfg = api.load_config("config.yaml")
print(cfg["data"]["velocity_range_kms"], cfg["disp"]["snr_min"])
```

```text
[0.4, 3.4] 10.0
```

`load_config` returns a dictionary with the defaults filled in and absolute paths. Every function that takes a configuration accepts the file name or this dictionary, whose values may be changed first. A changed dictionary is checked as the file is: a name that is not a setting, or a value of the wrong kind, is an error, and relative paths start from the folder of the file.

```python
cfg["cores"] = 8  # as --cores 8
api.run("disp", cfg)
api.run("inv", cfg)
```

The steps are `clean`, `orient`, `cc`, `clock`, `disp`, `sources`, `maps`, `twostep`, `inv`, `lcurve`, `starts`, `resolution`, `checker`, `azimuthal` and `joint`. They write the same files, figures and log as the command, and replace the results of an earlier run; the steps after it must then be run again. The options of the commands are arguments:

```python
api.run("checker", cfg, size=4)  # also flip_depth=0.5 or [0.5, 2], joint=True
```

`checker` also takes `waves`, `recover`, `only` and `without`, `resolution` takes `nodes` and `errors`, `maps` takes `weight`, `lcurve` takes `weights`, `starts` takes `change`. Where the command prints a message and stops, `run` raises an error with this message (`swant.config.ConfigError`, `swant.step.StepError`, `RuntimeError`).

## Results

The first argument of the `read_*` functions is a configuration or a result file (`stack.h5`, `dispersion.csv`, `reference.csv`, `vs_model.csv`, `maps.csv`). With a configuration they check, as the steps do, that the results belong to its present settings; a file is read as it is.

```python
lag, ccf, pairs, fs, ccf_rr = api.read_correlations(cfg)
print(ccf.shape, lag[0], lag[-1], fs)
print(pairs["sta1"][0], pairs["sta2"][0], pairs["dist_km"][0].round(3))
```

```text
(4950, 2001) -100.0 100.0 10.0
SY.D001 SY.D002 1.17
```

- `ccf[i]` is the correlation of `pairs[i]` at the lags `lag` (s). **Positive lags are waves travelling from station 1 (`sta1`) to station 2 (`sta2`)**, negative lags from station 2 to station 1.
- The correlations are the cross-correlation C itself, not its derivative (the Green's function is −dC/dt), and hold the vertical component. For Love waves `ccf` is the transverse and `ccf_rr` the radial component; otherwise `ccf_rr` is `None`.
- `pairs["count"]` is the number of segments stacked; 0 is a pair without data, whose correlation is zero.
- All correlations are read into memory.

```python
table = api.read_dispersion(cfg)
at = np.isclose(table["frequency_hz"], 1.0) & np.isfinite(table["c_kms"])
print(len(table), at.sum(), np.median(table["c_kms"][at]).round(3))
```

```text
65185 3126 2.007
```

One row per pair and frequency with an accepted phase (`c_kms`) or group velocity (`u_kms`); the one not accepted is NaN. Rejected values and their reasons are in `measurements.h5` ([files](files.md)).

```python
ref = api.read_reference(cfg)
print(ref.dtype.names)
```

```text
('frequency_hz', 'period_s', 'c_ref_kms', 'u_ref_kms', 'fj_pick_kms')
```

```python
lon, lat, depth, values = api.read_model(cfg)
vs = values["vs_kms"]
print(vs.shape, list(values))
k = np.argmin(abs(depth - 1.0))
seen = values["dws"][:, :, k] > 0
print(depth[k], vs[:, :, k][seen].min(), vs[:, :, k][seen].max())
```

```text
(36, 36, 12) ['vs_kms', 'dvs_percent', 'dws']
1.0 1.71359 2.91931
```

- The arrays are indexed `[longitude, latitude, depth]`, each axis increasing; for a map at one depth: `plt.pcolormesh(lon, lat, vs[:, :, k].T)`.
- `dws` is 0 at nodes without data, where the model is only the starting model and the smoothing. The last depth is the fixed half-space.
- From Love waves `vs_kms` is Vsh.
- `api.read_model(cfg, joint=True)`, with the configuration of the Rayleigh waves, reads the model of `swant joint` instead: `vsv_kms`, `vsh_kms`, their ratio `vsh_vsv`, `vs_voigt_kms`, `anisotropy_percent`, `dws_rayleigh`, `dws_love`, and `ratio_share`, `ratio_depth_centre_km` and `ratio_depth_thickness_km` ([how deep the ratio can be read](manual/6_inversion.md)). A warning says when one of the two waves was inverted again after `swant joint`.
- `api.read_model(cfg, azimuthal=True)` reads the Vsv, strength and fast direction of `swant azimuthal`, and `api.read_maps(cfg, azimuthal=True)` the same per period.
- To read the model of `swant twostep`, give the file: `api.read_model("output/5_twostep/data/vs_model.csv")`.

## One pair, one array

```python
i = np.flatnonzero(pairs["dist_km"] > 8)[0]
m = api.measure_dispersion(
    ccf[i], fs, pairs["dist_km"][i], ref["frequency_hz"], ref["c_ref_kms"], ref["u_ref_kms"], config=cfg
)
ok = m.reason == 0
print(ok.sum(), m.frequency[ok][:3], m.c[ok][:3].round(3))
```

```text
21 [0.55 0.6  0.65] [2.33  2.274 2.224]
```

- `ccf` is two-sided with zero lag in the middle, with the convention above. A correlation of another program that is a derivative, or has the opposite sign, must be turned to C first: a wrong convention shifts the phase velocities.
- The reference phase velocity fixes the number of cycles, so it must be right to about `disp.reference_error`. Without `u_ref` the group velocity of `c_ref` is used.
- `c` and `u` keep the rejected values: use them where `reason` and `reason_u` are 0. `swant.dispersion.reason_names` gives the names of the reasons.
- `config` gives the settings of the section `disp` and the wave; without it the defaults are used, for Rayleigh waves.
- `swant disp` also compares the sub-stacks (jackknife) and the pairs with each other, so other frequencies can be accepted, usually fewer; with the same reference the values themselves are the same, except with `disp.direction_correction`, which divides the bias out. For a line array or a 3-D reference model each pair has its own reference (`c_ref`, `u_ref` in `measurements.h5`).

```python
c = np.arange(0.5, 4, 0.01)
have = pairs["count"] > 0
image = api.fj_spectrum(ccf[have], fs, pairs["dist_km"][have], [0.5, 1.0, 2.0], c)
print(image.shape, c[image.argmax(axis=1)].round(2))
```

```text
(3, 350) [2.42 2.05 1.78]
```

One row per frequency, one column per velocity, large along the dispersion curves; where a higher mode is stronger, the largest value is on its curve. The values are not normalised. For Love waves give the transverse correlations and `ccf_rr=` the radial ones. The transform needs many pairs at different distances.

## A 1-D model

```python
depth = [0, 0.5, 1.0, 2.0]  # km
vs = [0.8, 1.2, 1.8, 2.5]  # km/s
periods = [0.5, 1.0, 2.0]  # s
print(api.phase_velocity(depth, vs, periods).round(3))
print(api.group_velocity(depth, vs, periods, wave="love").round(3))
```

```text
[0.893 1.084 1.728]
[0.845 0.854 0.867]
```

Vs is given at depth nodes, is linear between them and constant below the last one, as in the inversion; Vp and density follow from Vs (Brocher 2005), or `vp_vs=1.8` sets Vp/Vs. For layers of constant velocity put two nodes 0.0001 km apart at each boundary:

```python
print(api.phase_velocity([0, 0.4999, 0.5], [0.8, 0.8, 1.6], periods).round(3))
```

```text
[0.759 0.822 1.346]
```

Only the fundamental mode is computed, in a spherical earth. NaN: no such wave at this period.

## All functions

The text of `help()` for each function.

### Settings and steps

```{eval-rst}
.. autofunction:: swant.api.load_config
.. autofunction:: swant.api.run
.. autofunction:: swant.api.redraw
```

### Reading results

```{eval-rst}
.. autofunction:: swant.api.read_correlations
.. autofunction:: swant.api.read_dispersion
.. autofunction:: swant.api.read_reference
.. autofunction:: swant.api.read_model
.. autofunction:: swant.api.read_maps
```

### Measuring

```{eval-rst}
.. autofunction:: swant.api.measure_dispersion
.. autofunction:: swant.api.fj_spectrum
```

### Velocities of a 1-D model

```{eval-rst}
.. autofunction:: swant.api.phase_velocity
.. autofunction:: swant.api.group_velocity
```
