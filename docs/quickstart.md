# Quick start

[中文](quickstart.zh.md) | English

Two ways to a first result: a small synthetic array that needs no data of your own (about three minutes on 8 cores), and your own records.

## A small synthetic array

The repository contains the programs that make the synthetic data of the [examples](../examples/README.md). Here they compute one day of noise at 36 stations about 2 km apart, over ground with a slow basin, a slow dipping fault zone and a fast buried pluton. Run the commands in the folder of the repository, after [installing](installation.md) and activating the environment; the results go to a new folder beside it (about 0.3 GB).

```bash
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # no terrain: an invented place

swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml

python ../SWANT/examples/quick/plot.py my.yaml quick.png
```

`swant init` suggests the settings from the records and the station table and writes them, with comments, into `my.yaml`; the line after it turns off the terrain on the maps. Then each command does one step. The last line draws the result beside the true model. On 8 cores they took:

| Command | Time |
|---|---|
| `make_quick.py` | 40 s |
| `swant init`, `clean`, `cc` | 20 s |
| `swant disp` (the first run also compiles) | 20 s |
| `swant inv` | 1 min 40 s |

Look at these figures, in this order:

| Figure | What you should see |
|---|---|
| `output/1_clean/figures/stations.png` | The 36 stations, all with data |
| `output/2_cc/figures/ccf_sections.png` | From 0.5 to 1 Hz, two arrivals that move away from zero lag as the distance grows |
| `output/3_disp/figures/fj_reference.png` | A bright ridge that falls with frequency, and the black reference on it. Above about 2 Hz the ridge breaks up |
| `output/3_disp/figures/phase_curves.png` | Curves of 408 pairs around the median, 1.89 km/s at 1 Hz and 1.37 km/s at 2 Hz. They spread because the ground differs from place to place |
| `output/4_inv/figures/slices.png` | A slow patch in the south-west down to 0.6 km (the basin), a slow band from south to north-east (the fault zone), and from 0.6 km on a fast patch in the north (the pluton) |
| `quick.png` | The same three structures beside the true ones |

![True and recovered Vs of the quick example](../examples/quick/figures/quick.png)

*(a) Correlations against distance. (b) Phase velocities of all pairs and the reference. (c–e) True Vs perturbation. (f–h) Recovered.*

The structures come back blurred and, down to 1 km, with 50–74 % of their true amplitude. How far to trust such a model, and the examples of averaging kernels, Love waves and the joint inversion that build on this one, are in the [examples](../examples/README.md).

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
