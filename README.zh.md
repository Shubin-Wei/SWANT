<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/_static/logo/logo-dark.svg">
    <img src="docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**面波背景噪声成像，适用于从局部密集台阵到区域台网。**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/zh/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

中文 | [English](README.md)

SWANT 用背景噪声里的面波给地下成像，每一步一条命令，面状台阵和测线都能用。输入是连续记录或现成的互相关，可以得到（[各有一篇教程](https://shubin-wei.github.io/SWANT/zh/tutorial.zh.html)）：由瑞雷波求三维 Vs，由 Love 波求三维 Vsh，两种波联合求径向各向异性，以及相速度和群速度分布图。反演还可以使用群速度，或用波动走时代替射线走时。

**文档：[shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/zh/)**，包括[图库](https://shubin-wei.github.io/SWANT/zh/gallery.zh.html)，以及[与真实模型和已发表结果的对比](https://shubin-wei.github.io/SWANT/zh/comparison.zh.html)

![一个台阵的互相关、频散和 Vs 模型](docs/figures/home.png)

*100 个台站的合成台阵：互相关、频散曲线和 Vs 模型。*

## 安装

Linux，需要 conda（或 mamba）和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## 快速开始

36 个台站一天的合成噪声，从记录到三维 Vs 模型，8 核约三分钟。在仓库目录里运行：

```bash
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # 地点是虚构的，不画地形

swant clean -c my.yaml      # 匹配台站，清洗、降采样
swant cc    -c my.yaml      # 互相关并叠加
swant disp  -c my.yaml      # 测量相速度和群速度
swant inv   -c my.yaml      # 反演 Vs
```

图在 `output/<步骤>/figures/`。图怎样看、怎样用自己的记录，见[快速开始](https://shubin-wei.github.io/SWANT/zh/quickstart.zh.html)。

## 引用

请引用所用的方法，尤其是三维反演的 Fang et al. (2015)，以及本软件（[引用办法](https://shubin-wei.github.io/SWANT/zh/citing.zh.html)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
