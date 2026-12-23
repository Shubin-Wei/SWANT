# Quick start

[中文](quickstart.zh.md) | English

Two ways to a first result: a synthetic line that needs no data of your own (about seven minutes on 8 cores), and your own records.

## A small synthetic line

The repository contains the programs that make the synthetic data of the [examples](gallery.md). Here they compute 6 hours of noise at 81 stations 0.20 km apart, over ground whose velocity changes with depth only. Run the commands in the folder of the repository, after [installing](installation.md) and activating the environment; the results go to a new folder beside it (about 1 GB).

```bash
python examples/scripts/make_waveforms.py line ../swant_demo --hours 6 --cores 8
cd ../swant_demo
swant init -o my.yaml --raw raw --stations stations.txt --out output --array line --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml ../SWANT/examples/line/settings.yaml

swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

`swant init` suggests the settings from the records and the station table and writes them, with comments, into `my.yaml`; the line after it takes over the few settings of the example that differ. Then each command does one step. On a machine with 8 cores free they took:

| Command | Time |
|---|---|
| `make_waveforms.py` | 2 min 15 s |
| `swant init`, `clean`, `cc` | half a minute |
| `swant disp` (the first run also compiles) | 1.5 min |
| `swant inv` | 2.5 min |

Look at these figures, in this order:

| Figure in `output/` | What you should see |
|---|---|
| `1_clean/figures/stations.png` | A line of 16 km; one station, `SY.L073`, was given no records on purpose and stays an open circle |
| `2_cc/figures/ccf_sections.png` | Arrivals that move away from zero lag as the distance grows |
| `3_disp/figures/fj_reference.png` | A bright ridge that falls with frequency, and the black reference on it. Above about 3 Hz the line is spatially aliased, and the log warns of it |
| `3_disp/figures/phase_curves.png` | One bundle of curves around the median: 1.90 km/s at 1 Hz, 1.38 km/s at 2 Hz and 0.99 km/s at 5 Hz (true: 1.94, 1.38 and 0.98). Below 0.8 Hz the line is too short, and few pairs are accepted |
| `4_inv/figures/start_model.png` | Velocity that rises with depth. The true model has 0.95 km/s at the surface and 1.85 km/s at 0.3–0.6 km (`examples/scripts/models.txt`) |
| `4_inv/figures/section_A.png` | Nearly flat layers: the ground has no lateral structure, so what varies along the line is the error |

With only 6 hours of noise the measurements scatter more than in the [examples](gallery.md), which use 48 hours. The examples also contain a model with a basin, a fault zone and a pluton, and take 20 to 40 minutes.

## Your own records

After activating the environment, work in your own project directory. Prepare:

- Continuous vertical-component recordings in a format ObsPy reads (e.g. miniSEED, SAC), in any folder layout.
- A station table with a header (required `station longitude latitude`; optional `network elevation`), or StationXML. Codes must match the recording headers.

Without your own data, `swant download` fetches both, with the instrument responses, from FDSN data centres (tutorial, [records from open data centres](tutorial/download.md)).

Read [tutorial section 0](tutorial/0_prepare.md), and initialize with your own paths:

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

For a line add `--array line`. The default phase velocity range is 0.15–3.2 km/s (2.5–4.5 km/s when the longest pair exceeds 100 km); if local velocities are known, add `--velocity SLOW FAST` (km/s). Review the generated my.yaml, then run one step at a time, following the [tutorial](tutorial.md) for result checks.

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

After each command open the figures it has written; the [tutorial](tutorial.md) says what to look for and what to do when something looks wrong.

Optionally run `swant lcurve -c my.yaml` to assess the smoothing weight, set `inv.weight`, and rerun inversion. Choose a checkerboard cell size at least twice the horizontal spacing in the inversion log. For example, for spacing no greater than 1 km:

```bash
swant checker -c my.yaml --size 2
```

`swant resolution -c my.yaml` tells, depth by depth, over which width and depth range the final model is an average.
