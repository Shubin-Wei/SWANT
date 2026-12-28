# SWANT

中文 | [English](index.md)

**SWANT**（*Surface-Wave Ambient Noise Tomography*）是一个 Python 程序，用背景噪声里的面波给地下成像：从连续地震记录出发，得到三维横波速度模型。

把两个台站记录的噪声做互相关，就得到在两台之间传播的面波。周期越长的面波穿透越深，所以它的速度随周期变化。SWANT 测量每一对台站之间的面波速度，再反演出台阵下方的横波速度（Vs）。每一步是一条命令，结果写进各自的文件夹，并画出检查用的图。

## 流程

![SWANT 的各个步骤：从连续记录到经过检验的速度模型](figures/workflow.svg)

[教程](tutorial/download.zh.md)用黄石一带的公开记录，把这些步骤完整做一遍。

## 功能

| | |
|---|---|
| **台阵** | [面状台阵](gallery/dense_array.zh.md)、[测线](gallery/line.zh.md)；从几公里的密集台阵到[上千公里的区域台网](tutorial/download.zh.md) |
| **输入数据** | [本地连续记录](prepare.zh.md)（ObsPy 能读的格式，如 miniSEED、SAC）；[从 FDSN 数据中心下载](tutorial/download.zh.md)；[已算好的互相关](gallery/existing_correlations.zh.md)（SAC）；[现成频散](gallery/existing_dispersion.zh.md) |
| **波的类型** | [瑞雷波](tutorial/dispersion.zh.md)（垂直分量）、[Love 波](gallery/love.zh.md)（两个水平分量） |
| **频散测量** | 由台阵的频率–贝塞尔（F-J）谱得到[参考曲线](gallery/reference_curve.zh.md)；单台对[相速度和群速度](tutorial/dispersion.zh.md) |
| **成像** | 各周期[相速度、群速度图](gallery/velocity_maps.zh.md)；由走时[直接反演](tutorial/inversion.zh.md)三维 Vsv、Vsh；两种波[联合反演](gallery/radial_anisotropy.zh.md)径向各向异性 |
| **走时计算** | [弯曲射线](tutorial/inversion.zh.md)；或[按波动方程计算](gallery/wave_travel_times.zh.md)，适用于与波长大小相近的构造 |
| **改正** | [噪声来向不均匀](gallery/noise_direction.zh.md)、[第一高阶模式](gallery/higher_mode.zh.md)、[地形](gallery/topography.zh.md)、[衰减](gallery/attenuation.zh.md) |
| **噪声源** | [噪声方向](tutorial/correlate.zh.md#噪声的方向)；[台阵附近噪声源的位置](gallery/noise_sources.zh.md) |
| **结果检验** | [棋盘](gallery/checkerboard.zh.md)、[分辨长度和误差](gallery/averaging_kernels.zh.md)、[平滑权重](gallery/smoothing_weight.zh.md)（L 曲线）、[起始模型](gallery/starting_models.zh.md) |
| **运行方式** | [每步一条命令](commands.zh.md)，一个[配置文件](parameters.zh.md)；结果为 CSV 和 HDF5，[可用 Python 读取](api.zh.md)；[图用 GMT 绘制](gallery/imaging.zh.md) |

不包括：方位各向异性、时间变化监测、体波成像。

## 安装

在 Linux 上，需要 conda 和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

[安装](installation.zh.md)一页还有一个两分钟的例子。

## 引用

在论文中使用 SWANT 时，请引用本程序和所用的方法，文献见[怎样引用](citing.zh.md)。提问和报告错误请到 [GitHub](https://github.com/Shubin-Wei/SWANT/issues)。

```{toctree}
:hidden:
:caption: 入门

installation.zh
prepare.zh
```

```{toctree}
:hidden:
:caption: 教程

tutorial/download.zh
tutorial/clean.zh
tutorial/correlate.zh
tutorial/dispersion.zh
tutorial/inversion.zh
tutorial/checks.zh
```

```{toctree}
:hidden:
:caption: 图库

成像 <gallery/imaging.zh>
数据 <gallery/data.zh>
改正 <gallery/corrections.zh>
检验 <gallery/checks.zh>
```

```{toctree}
:hidden:
:caption: 验证

validation/synthetic.zh
validation/published.zh
validation/steps.zh
```

```{toctree}
:hidden:
:caption: 手册

manual/index.zh
limits.zh
commands.zh
parameters.zh
files.zh
troubleshooting.zh
api.zh
```

```{toctree}
:hidden:
:caption: 关于

citing.zh
references.zh
changelog.zh
contributing.zh
```
