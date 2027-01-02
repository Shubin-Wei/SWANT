# Installation

[中文](installation.zh.md) | English

SWANT runs on Linux, macOS and Windows with WSL 2, and needs Python 3.12 or newer. Install the packages it uses with [conda](https://conda-forge.org/download/), among them GMT and PyGMT, which draw the figures, and SWANT itself with pip:

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
swant check
```

The first command can take some minutes; if it stays at `Solving environment`, see [Common problems](#common-problems). `swant check` lists the packages and reports missing ones. Activate the environment in every new terminal with `conda activate swant`.

## A first example

`swant example` computes one day of synthetic noise at 36 stations over a known model. The steps below turn the records into a model of the shear velocity; on 6 cores they take about 5 minutes.

The commands use 80 % of the idle cores. On a shared computer, limit them with an option such as `--cores 6`.

```bash
swant example quick -o quick
swant init -o quick.yaml --raw quick/raw --stations quick/stations.txt \
    --out quick_output --velocity 0.4 3.4
swant clean -c quick.yaml
swant cc -c quick.yaml
swant disp -c quick.yaml
swant inv -c quick.yaml
```

Each step writes its results to a folder of its own in `quick_output/`, with the figures in `figures/`. The maps of the model are in `quick_output/4_inv/figures/slices.png`:

![Vs at six depths in the example](figures/installation/quick.svg)

*Vs at six depths. Slow (red): a sedimentary basin beside a fault zone; fast (blue): a granite body. The grey background is the real relief of the area and has nothing to do with the model.*

`swant disp` prints two warnings about the reference curve. Half of the array stands on rock and half on a basin, and one average curve cannot fit both, so you can go on in this example. With your own records, check them as described in [Troubleshooting](troubleshooting.md#the-reference-rises-with-frequency).

The [tutorials](tutorials/regional.md) explain every step and figure. To start with your own records, see [Preparing data](prepare.md).

## Update

```bash
pip install --upgrade swant
swant --version
```

The [changelog](changelog.md) says what is new and which steps to repeat.

## Development version

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant-dev
```

## Common problems

**Conda searches for packages for a long time.** Versions before 23.10 are slow (`conda --version`). Update conda, or use `mamba` with the same options.

**`swant: command not found`.** The environment is not active: `conda activate swant`.

**`swant check` reports `pygmt MISSING`.** pip alone does not install the GMT library: `conda install -c conda-forge gmt pygmt`.

**Maps are drawn without relief.** GMT downloads the elevations when it first needs them. Without internet access, name a grid file in `plots.relief`.
