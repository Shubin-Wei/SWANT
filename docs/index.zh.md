# SWANT

中文 | [English](index.md)

SWANT 是用于背景噪声面波成像的开源软件，涵盖从连续地震记录到三维横波速度模型的全部步骤：预处理、互相关、频散测量、反演和分辨率评价。适用于密集台阵、测线和区域台网。

## 流程

::::{grid} 2 3 6 6
:gutter: 4
:class-container: steps

:::{grid-item-card} 数据
:img-top: figures/home/data.png
:img-alt: 台站分布图
:link: tutorials/regional.zh
:link-type: doc

`swant download`
:::
:::{grid-item-card} 预处理
:img-top: figures/home/clean.png
:img-alt: 记录的时频图
:link: tutorials/regional.zh
:link-type: doc

`swant clean`
:::
:::{grid-item-card} 互相关
:img-top: figures/home/cc.png
:img-alt: 互相关函数随台间距的变化
:link: tutorials/regional.zh
:link-type: doc

`swant cc`
:::
:::{grid-item-card} 频散测量
:img-top: figures/home/disp.png
:img-alt: 一个台对的相速度
:link: tutorials/regional.zh
:link-type: doc

`swant disp`
:::
:::{grid-item-card} 反演
:img-top: figures/home/inv.png
:img-alt: 40 km 深处的 Vs
:link: tutorials/regional.zh
:link-type: doc

`swant inv`
:::
:::{grid-item-card} 检验
:img-top: figures/home/checker.png
:img-alt: 恢复的棋盘
:link: features/tests.zh
:link-type: doc

`swant checker`
:::
::::

教程[区域台网](tutorials/regional.zh.md)用 USArray 的记录走完这些步骤。

## 主要功能

::::{div} features

三维横波速度
: 由瑞雷波或 Love 波的走时直接反演，也可以先求各周期的速度图，再逐点反演。

径向各向异性
: 瑞雷波和 Love 波联合反演，得到 Vsv 和 Vsh/Vsv。

方位各向异性
: 区域台网下方各深度的快波方向和强度。

分辨率与误差
: 棋盘检验、平均核、分辨长度和横波速度的标准差。

噪声源与台站检查
: 噪声来向、台阵近旁的噪声源、水平分量方位和台站时钟。

::::

## 安装

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

支持的系统和第一个例子见[安装](installation.zh.md)，计划中的功能见[开发计划](roadmap.zh.md)。

```{toctree}
:hidden:
:caption: 入门

installation.zh
prepare.zh
```

```{toctree}
:hidden:
:caption: 教程

tutorials/regional.zh
tutorials/dense.zh
tutorials/line.zh
tutorials/anisotropy.zh
```

```{toctree}
:hidden:
:caption: 功能

features/data.zh
features/correlation.zh
features/dispersion.zh
features/inversion.zh
features/tests.zh
```

```{toctree}
:hidden:
:caption: 参考

validation.zh
manual/index.zh
commands.zh
parameters.zh
files.zh
troubleshooting.zh
api.zh
```

```{toctree}
:hidden:
:caption: 关于

roadmap.zh
citing.zh
changelog.zh
```
