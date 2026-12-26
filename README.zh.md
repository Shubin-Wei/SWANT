<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/_static/logo/logo-dark.svg">
    <img src="docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**面波背景噪声成像，适用于从局部密集台阵到区域台网：从连续记录到三维横波速度模型。**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/zh/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

中文 | [English](README.md)

SWANT 把台阵的连续地震记录变成三维横波速度（Vs）模型，每一步一条命令。面状台阵和测线都能用，瑞雷波和 Love 波都能测。

**教程、示例和参考都在网站上：[shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/zh/)**

![合成台阵的真实 Vs 与反演结果：0.3 km 深的平面图和一条剖面](docs/figures/home.png)

*答案已知的检验：100 台，约 14 × 14 km。左为真实模型，右为 SWANT 的反演结果。红色比周围慢，蓝色比周围快。*

## 安装

Linux，需要 conda（或 mamba）和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## 最短的例子

36 个台站一天的合成噪声，从记录做到三维 Vs 模型，8 核约三分钟。在仓库目录里运行：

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

图在 `output/<步骤>/figures/`。图上应该看到什么、怎样用自己的记录，见[快速开始](https://shubin-wei.github.io/SWANT/zh/quickstart.zh.html)。

## 引用

请引用所用的方法，尤其是三维反演的 Fang et al. (2015)，以及本软件（[引用办法](https://shubin-wei.github.io/SWANT/zh/citing.zh.html)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
