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

SWANT 是一个 Python 程序，用背景噪声里的面波给地下成像：从连续地震记录出发，得到三维横波速度模型。每一步是一条命令。它适用于面状台阵和测线，可用原始记录或已算好的互相关，支持瑞雷波和 Love 波；除了 Vs 和 Vsh，还能得到径向各向异性，以及各周期的相速度图和群速度图。

**文档：[shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/zh/)**，包括[教程](https://shubin-wei.github.io/SWANT/zh/tutorial/download.zh.html)、附有完整命令的[图库](https://shubin-wei.github.io/SWANT/zh/gallery/imaging.zh.html)，以及与[真实模型](https://shubin-wei.github.io/SWANT/zh/validation/synthetic.zh.html)、[已发表模型](https://shubin-wei.github.io/SWANT/zh/validation/published.zh.html)的对比

![SWANT 的各个步骤：从连续记录到经过检验的速度模型](docs/figures/workflow.svg)

## 安装

Linux，需要 conda（或 mamba）和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

画图用的 GMT 和 PyGMT 由 conda 一并安装。

## 两分钟的例子

36 个台站一天的合成噪声，从记录到三维 Vs 模型，8 核：

```bash
bash examples/quick/run.sh ../swant_quick 8
```

图在 `../swant_quick/output/<步骤>/figures/`。用自己的记录，见[准备数据](https://shubin-wei.github.io/SWANT/zh/prepare.zh.html)。

## 引用

请引用所用的方法，尤其是三维反演的 Fang et al. (2015)，以及本软件（[引用办法](https://shubin-wei.github.io/SWANT/zh/citing.zh.html)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
