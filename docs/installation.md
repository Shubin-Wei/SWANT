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

`environment.yml` includes `pip -e .`, so creating the environment also installs SWANT in editable mode from the cloned repository. After activating the environment, run `command -v swant` and `swant --version` to check the launcher path and version. Run `python -c 'import swant; print(swant.__file__)'` to check the package location; it should point into the cloned checkout.

## The same versions as ours

`environment.yml` takes the newest version of every package. To repeat a result with exactly the packages that the tests of this version ran with (Linux, x86-64), create the environment from the full list instead:

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
swant check
```

## Maps

GMT through PyGMT (both installed by the environment; with pip, the extra `.[maps]` and a GMT library) draws the maps; without them data processing continues, but maps and sections may be absent.

## Update

In the cloned repository:

```bash
git pull
conda env update -f environment.yml
swant --version
```

## The documentation on your computer

The pages can be read as they are on GitHub. To build this website locally, in an environment of its own:

```bash
python -m venv docs-env
docs-env/bin/pip install -r docs/requirements.txt
docs-env/bin/sphinx-build docs build/docs/en
docs-env/bin/sphinx-build -t zh docs build/docs/zh
```

Then open `build/docs/en/index.html` (English) or `build/docs/zh/index.html` (Chinese) in a browser.
