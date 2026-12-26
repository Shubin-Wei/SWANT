# 教程

中文 | [English](tutorial.md)

按想得到的结果选一篇。每种成像方法的教程都从数据开始，到与已知答案对比为止，所有命令都在同一页上。

## 成像方法

| 教程 | 得到什么 | 用什么数据 |
|---|---|---|
| [瑞雷波](tutorial/rayleigh.zh.md) | 三维 Vs | 垂直分量记录，或 ZZ 互相关 |
| [Love 波](tutorial/love.zh.md) | 三维 Vsh | 两个水平分量的记录，或 TT 和 RR 互相关 |
| [瑞雷波与 Love 波联合反演](tutorial/joint.zh.md) | Vsv 和 Vsh/Vsv（径向各向异性） | 上面两种 |
| [相速度和群速度分布图](tutorial/velocity_maps.zh.md) | 每个周期一张图 | 测得的速度，两种波都行 |
| [群速度反演](tutorial/group_velocity.zh.md) | 三维 Vs 或 Vsh | 测得的群速度，可以加上相速度 |
| [波动走时反演](tutorial/wave_travel_times.zh.md) | 三维 Vs 或 Vsh，用于大小与波长相近的异常体 | 测得的相速度 |

## 共同步骤

从记录到速度这一段，各种方法都一样。教程里给出了命令；下面几页说明每一步之后看什么、改什么。

| 步骤 | 命令 | 结果 |
|---|---|---|
| [准备输入](tutorial/0_prepare.zh.md) | `swant init` | 配置文件 |
| [清洗记录](tutorial/1_clean.zh.md) | `swant clean` | 采样时刻统一的逐日记录 |
| [互相关与叠加](tutorial/2_correlate.zh.md) | `swant cc` | 每个台对一条互相关 |
| [测量频散](tutorial/3_dispersion.zh.md) | `swant disp` | 每个台对的相速度和群速度 |
| [重跑、重画与导出](tutorial/reruns.zh.md) | `swant figures`、`swant export-sac` | |
| [用 Python 画自己的图](tutorial/python.zh.md) | `swant.api` | |

每一步都写出一个目录，里面有 `figures/`、`data/`、`log.txt` 和 `params.yaml`（所用的设置）。先看完这一步的图，再运行下一步。

## 数据与台阵

| 页面 | 什么时候用 |
|---|---|
| [面状台阵](tutorial/areal.zh.md) | 台站分布在一片区域里 |
| [测线](tutorial/line.zh.md) | 台站排成一条线，结果是一条剖面 |
| [区域台网](tutorial/regional.zh.md) | 台间距几十公里，周期几秒以上 |
| [读入现成的互相关](tutorial/existing_correlations.zh.md) | 手里是互相关，没有原始记录 |
| [下载公开记录](tutorial/download.zh.md) | 没有自己的记录，或者想加上固定台网 |

## 改正与检验

| 页面 | 用在哪一步 | 什么时候用 |
|---|---|---|
| [水平通道的方位](howto/azimuths.zh.md) | `swant clean` 之后 | 每次使用水平分量之前 |
| [参考曲线](howto/reference.zh.md) | `swant disp` 里 | F-J 谱只在部分频带清楚，或者完全不清楚 |
| [噪声来自一侧](howto/noise_direction.zh.md) | `swant disp` 里 | 面状台阵，噪声大多来自一侧 |
| [台阵附近的噪声源](howto/noise_sources.zh.md) | `swant disp` 之后 | 有些台对在面波之前还有到时 |
| [第一高阶模式](howto/higher_mode.zh.md) | 第一次反演之后，`swant disp` 里 | 还有一条与基阶一样强的脊 |
| [地形](howto/topography.zh.md) | `swant disp` 和后面各步 | 坡度超过约 0.1 |
| [衰减](howto/attenuation.zh.md) | `swant inv` 里 | 地层松散、频带宽，并且已知 Q |
| [平滑权重](howto/smoothing_weight.zh.md) | `swant inv` 之后 | 解释异常强弱之前 |
| [棋盘检验](howto/checkerboard.zh.md) | `swant inv` 之后 | 想知道多大的构造在哪些深度能恢复 |
| [起始模型的影响](howto/starting_models.zh.md) | `swant inv` 之后 | 解释速度本身的大小之前，尤其是模型底部 |
| [平均核与误差](howto/averaging_kernels.zh.md) | `swant inv` 之后 | 给出构造的宽度、深度或误差之前 |

```{toctree}
:hidden:
:caption: 成像方法

tutorial/rayleigh.zh
tutorial/love.zh
tutorial/joint.zh
tutorial/velocity_maps.zh
tutorial/group_velocity.zh
tutorial/wave_travel_times.zh
```

```{toctree}
:hidden:
:caption: 共同步骤

tutorial/0_prepare.zh
tutorial/1_clean.zh
tutorial/2_correlate.zh
tutorial/3_dispersion.zh
tutorial/reruns.zh
tutorial/python.zh
```

```{toctree}
:hidden:
:caption: 数据与台阵

tutorial/areal.zh
tutorial/line.zh
tutorial/regional.zh
tutorial/existing_correlations.zh
tutorial/download.zh
```

```{toctree}
:hidden:
:caption: 改正与检验

howto/azimuths.zh
howto/reference.zh
howto/noise_direction.zh
howto/noise_sources.zh
howto/higher_mode.zh
howto/topography.zh
howto/attenuation.zh
howto/smoothing_weight.zh
howto/checkerboard.zh
howto/starting_models.zh
howto/averaging_kernels.zh
```
