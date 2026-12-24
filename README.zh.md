# SWANT

**面波背景噪声成像，适用于从局部密集台阵到区域台网：从连续记录到三维横波速度模型。**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

中文 | [English](README.md)

SWANT（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）是背景噪声成像的命令行工具，适用于从局部密集（节点）台阵到区域台网的面状或线状台阵。输入垂直分量连续记录和台站表，输出台对间的瑞雷（Rayleigh）波相速度、群速度和三维横波速度（Vs）模型。有两个水平分量时还可以测 [Love 波](docs/tutorial/love_waves.zh.md)，并把两种波放在一起反演[径向各向异性](docs/tutorial/joint_inversion.zh.md)。每一步都写出设置、日志、结果和图，检查后再继续。

![SWANT 处理流程](docs/figures/workflow.zh.png)

*合成面阵上的处理流程。上两排是四个主要步骤，分别画一个台对和所有台对（黑线为真实曲线）；下排是可选的步骤：L 曲线、2.5 km 棋盘、平均核、与 Love 波的联合反演（取自[联合反演示例](examples/README.zh.md#jointvsv-与-vshvsv)）。c、U 为相速度和群速度，dVs 为 Vs 扰动。*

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

- [快速开始](docs/quickstart.zh.md)：上面的例子，然后换成自己的数据
- [教程](docs/tutorial.zh.md)：每步怎样运行、怎样检查结果，以及选做专题
- [参数](docs/parameters.zh.md)：配置项、默认值及依据；[输入与输出文件](docs/files.zh.md)
- [方法](docs/methods.zh.md)：原理、公式、出处，[局限](docs/methods/8_limits.zh.md)和[检验到什么程度](docs/methods/10_tests.zh.md)
- [Python 函数](docs/api.zh.md)：在脚本里运行各步、读取结果
- [示例图库](docs/gallery.zh.md)和[示例](examples/README.zh.md)：合成数据、图与准确度
- [Releases](https://github.com/Shubin-Wei/SWANT/releases)：版本改动

## 引用

请引用所用方法的文献（列在[参考文献](docs/references.zh.md)），尤其是三维反演的 Fang et al. (2015)，以及本软件（[CITATION.cff](CITATION.cff)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
