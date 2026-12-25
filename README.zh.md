# SWANT

**面波背景噪声成像，适用于从局部密集台阵到区域台网：从连续记录到三维横波速度模型。**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

中文 | [English](README.md)

SWANT 是命令行程序，适用于面状台阵和测线，从局部密集（节点）台阵到区域台网。它由垂直分量连续记录和台站表得到台站之间瑞雷波的相速度和群速度，再得到三维横波速度（Vs）模型。有两个水平分量时，还可以测 [Love 波](docs/howto/love_waves.zh.md)、求[径向各向异性](docs/howto/joint_inversion.zh.md)。每一步都写出设置、日志、结果和图，检查后再继续。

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

详细说明见[安装](docs/installation.zh.md)。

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

图在 `output/<步骤>/figures/`。图上应该看到什么、怎样用自己的记录，见[快速开始](docs/quickstart.zh.md)。

## 文档

| 想做什么 | 看哪里 |
|---|---|
| 学背景噪声的基础 | [从噪声到波](docs/basics/1_noise_to_waves.zh.md)及其后各页 |
| 处理自己的台阵 | [教程](docs/tutorial.zh.md)，以及[每种方法一页](docs/howto.zh.md) |
| 查设置或文件 | [参数](docs/parameters.zh.md)、[输入与输出文件](docs/files.zh.md)、[Python 函数](docs/api.zh.md) |
| 看懂报错 | [常见报错](docs/troubleshooting.zh.md) |
| 了解原理、检验和局限 | [方法](docs/methods.zh.md)、[检验到什么程度](docs/tests.zh.md)、[局限](docs/limits.zh.md) |
| 看结果与真值的对比 | [示例图库](docs/gallery.zh.md) |

这些页面也可以在自己的电脑上生成网站（[办法](docs/contributing.zh.md#修改文档)）。各版本的改动见[更新记录](docs/changelog.zh.md)。

## 引用

请引用所用的方法，尤其是三维反演的 Fang et al. (2015)，以及本软件（[引用办法](docs/citing.zh.md)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
