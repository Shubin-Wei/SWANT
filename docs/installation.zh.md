# 安装

中文 | [English](installation.md)

SWANT 在 Linux 上运行，需要 Python 3.11 至 3.13。先装好 conda（或 mamba）和 git，然后：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

整个过程约十分钟，主要是下载。conda 低于 23.10 时（`conda --version`），光是求解依赖就可能超过半小时：改用 `mamba env create -f environment.yml`，或先升级 conda。

SWANT 从克隆的文件夹安装，请保留这个文件夹。`swant check` 列出找到的程序包，并说明缺了什么。

## 固定程序包版本

`environment.yml` 装的是各个包的最新版本。需要固定版本时（Linux，x86-64），例如以后要重复同一个结果，改用完整清单创建环境：

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
swant check
```

## 地图

平面图和剖面由 GMT 通过 PyGMT 绘制，环境里已包含两者。用 pip 安装时，要加上 `.[maps]` 并另装 GMT 库；没有它们也能计算，只是不画这些图。

## 更新

在克隆的仓库里运行：

```bash
git pull
conda env update -f environment.yml
swant --version
```

```{toctree}
:hidden:

quickstart.zh
troubleshooting.zh
changelog.zh
citing.zh
contributing.zh
architecture.zh
```
