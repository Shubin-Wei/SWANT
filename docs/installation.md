# Installation

[中文](installation.zh.md) | English

SWANT runs on Linux with Python 3.11 to 3.13. Conda installs everything it needs, including GMT and PyGMT, which draw the figures.

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

This takes about ten minutes. `swant check` lists the packages found and names any that are missing. SWANT runs from the cloned folder, so keep it.

## A two-minute example

The example makes one day of synthetic noise at 36 stations and takes it through all steps:

```bash
bash examples/quick/run.sh ../swant_quick 8
```

`../swant_quick` is a new folder for data and results (0.3 GB), and 8 is the number of cores. The figures are in `../swant_quick/output/<step>/figures/`. The last lines on the screen compare the model with the true one: down to 1 km depth the correlation should be 0.71–0.83.

![Vs at six depths in the example](figures/gallery/quick.svg)

*Vs of the example at six depths. The [true model](validation/synthetic.md#the-true-model) has a slow basin in the south-west, a slow fault zone and, from 0.6 km down, a fast body in the north.*

Keep the folder: many examples of the gallery continue from it.

## Update

In the cloned folder:

```bash
git pull
conda env update -f environment.yml
swant --version
```

The [changelog](changelog.md) says what is new and which steps to repeat.

## Fixed package versions

`environment.yml` installs the newest versions of the packages. To repeat a result later with exactly the same versions (Linux, x86-64), use the full list:

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
```

## Common problems

| Problem | Solution |
|---|---|
| Conda searches for packages for a long time | conda before 23.10 is slow (`conda --version`): update it, or use `mamba env create -f environment.yml` |
| `swant: command not found` | `conda activate swant` in every new terminal |
| `swant check` reports `pygmt MISSING` | `conda install -c conda-forge gmt pygmt`; pip alone does not install the GMT library |
| Maps are drawn without relief | GMT downloads the elevations when it first needs them; without internet access give a grid file in `plots.relief` |
