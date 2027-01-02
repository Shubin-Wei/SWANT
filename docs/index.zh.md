# SWANT

中文 | [English](index.md)

SWANT 是用于背景噪声面波成像的开源软件，涵盖从连续地震记录到三维横波速度模型的全部步骤：预处理、互相关、频散测量、反演和分辨率评价。适用于密集台阵、测线和区域台网。

## 步骤与功能

::::{grid} 1 2 3 3
:gutter: 4
:class-container: steps

:::{grid-item}
[![台站分布图](figures/home/data.png)](guide/data.zh.md)

**[1. 数据](guide/data.zh.md)**

- [从数据中心下载](guide/data.zh.md#下载)
- [自己的记录](guide/data.zh.md#记录)
- [现成的互相关或频散曲线](guide/data.zh.md#现成的互相关)
:::
:::{grid-item}
[![记录的时频图](figures/home/clean.png)](guide/cleaning.zh.md)

**[2. 预处理](guide/cleaning.zh.md)**

- [去除仪器响应、对齐时间](guide/cleaning.zh.md)
- [水平分量的方位](guide/cleaning.zh.md#水平分量的方位)
:::
:::{grid-item}
[![互相关函数随台间距的变化](figures/home/cc.png)](guide/correlation.zh.md)

**[3. 互相关](guide/correlation.zh.md)**

- [噪声方向](guide/correlation.zh.md#噪声方向)
- [台站时钟](guide/correlation.zh.md#台站时钟)
- [台阵附近的噪声源](guide/correlation.zh.md#台阵附近的噪声源)
:::
:::{grid-item}
[![一个台对的相速度](figures/home/disp.png)](guide/dispersion.zh.md)

**[4. 频散测量](guide/dispersion.zh.md)**

- [每个台对的相速度和群速度](guide/dispersion.zh.md)
- [由台阵谱得到参考曲线](guide/dispersion.zh.md#参考曲线)
- [单侧噪声改正](guide/dispersion.zh.md#单侧噪声)
:::
:::{grid-item}
[![40 km 深处的 Vs](figures/home/inv.png)](guide/inversion.zh.md)

**[5–7. 反演](guide/inversion.zh.md)**

- [三维 Vs](guide/inversion.zh.md)
- [速度图与两步法](guide/inversion.zh.md#速度图)
- [径向各向异性](guide/radial_anisotropy.zh.md)
- [方位各向异性](guide/azimuthal_anisotropy.zh.md)
:::
:::{grid-item}
[![恢复的棋盘](figures/home/checker.png)](guide/resolution.zh.md)

**[8. 检验](guide/resolution.zh.md)**

- [棋盘检验](guide/resolution.zh.md#棋盘检验)
- [分辨长度与标准差](guide/resolution.zh.md#分辨长度与标准差)
- [平均核](guide/resolution.zh.md#平均核)
:::
::::

[使用指南](guide/data.zh.md)用 USArray 的记录走完这些步骤。[算例](examples/basin_fault.zh.md)把结果与真实模型对比，[验证](validation.zh.md)把 SWANT 与已发表的模型对比。

## 安装

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
```

支持的系统和第一个例子见[安装](installation.zh.md)。

## 引用

使用 SWANT 时请引用本软件；用到三维反演时，请同时引用 Fang 等（2015），见[引用](citing.zh.md)。

```{toctree}
:hidden:
:caption: 入门

installation.zh
```

```{toctree}
:hidden:
:caption: 使用指南

guide/data.zh
guide/cleaning.zh
guide/correlation.zh
guide/dispersion.zh
guide/inversion.zh
guide/radial_anisotropy.zh
guide/azimuthal_anisotropy.zh
guide/resolution.zh
```

```{toctree}
:hidden:
:caption: 算例

examples/basin_fault.zh
examples/line_section.zh
```

```{toctree}
:hidden:
:caption: 方法与验证

manual/index.zh
limits.zh
validation.zh
references.zh
```

```{toctree}
:hidden:
:caption: 参考手册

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
