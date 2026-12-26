# Installation

[中文](installation.zh.md) | English

SWANT runs on Linux with Python 3.11 to 3.13. You need conda (or mamba) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

This takes about ten minutes, most of it the download. With a conda older than 23.10 finding the packages alone can take more than half an hour (`conda --version`): use `mamba env create -f environment.yml` instead, or update conda.

SWANT is installed from the cloned folder, so keep the folder. `swant check` lists the packages found and says what is missing.

## Fixed package versions

`environment.yml` installs the newest version of every package. For an environment with fixed versions (Linux, x86-64), for example to repeat a result later, use the full list instead:

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
swant check
```

## Maps

Maps and sections are drawn with GMT through PyGMT. The environment includes both. If you install with pip, add the extra `.[maps]` and a GMT library; the data are processed without them, but the maps are left out.

## Update

In the cloned repository:

```bash
git pull
conda env update -f environment.yml
swant --version
```

## The documentation on your computer

The pages can be read as they are on GitHub. How to build this website locally is in [Contributing](contributing.md#change-the-documents).
