<h1><picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/_static/logo/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/_static/logo/logo-light.svg" alt="SWANT" height="72">
</picture></h1>

**面波背景噪声成像**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-website-blue)](https://shubin-wei.github.io/SWANT/zh/)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://github.com/Shubin-Wei/SWANT/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/Shubin-Wei/SWANT/blob/main/LICENSE)

中文 | [English](https://github.com/Shubin-Wei/SWANT/blob/main/README.md)

SWANT 是用背景噪声中的面波成像的开源软件，涵盖从连续地震记录到三维横波速度模型的全部步骤：预处理、互相关、频散测量、反演和分辨率检验，适用于密集台阵、测线和区域台网。

- 由瑞雷波或 Love 波得到横波速度，可直接反演，也可先作速度分布图
- 径向和方位各向异性
- 棋盘检验、平均核和模型的标准差
- 噪声方向、台阵附近的噪声源、仪器方位和台站时钟

**文档：[shubin-wei.github.io/SWANT](https://shubin-wei.github.io/SWANT/zh/)**

![由 USArray 记录得到的六个深度上的 Vs](https://raw.githubusercontent.com/Shubin-Wei/SWANT/main/docs/figures/regional/slices.svg)

*由三个月 USArray 记录得到的横波速度（[使用指南](https://shubin-wei.github.io/SWANT/zh/guide/inversion.zh.html)）。*

## 安装

适用于 Linux、macOS 和带 WSL 2 的 Windows：

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

[安装](https://shubin-wei.github.io/SWANT/zh/installation.zh.html)页有第一个例子，用自己的记录见[数据准备](https://shubin-wei.github.io/SWANT/zh/guide/data.zh.html)。

## 引用

请引用本软件；使用三维反演时，请同时引用 Fang 等（2015）（[引用方法](https://shubin-wei.github.io/SWANT/zh/citing.zh.html)）。

## 许可证

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang 等 2015，MIT 许可证）的 Python 移植，包括其中取自 FMST 的快速行进走时计算（Rawlinson & Sambridge 2005）和取自 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013，MIT 许可证）；原许可声明见 [LICENSE](https://github.com/Shubin-Wei/SWANT/blob/main/LICENSE)。
