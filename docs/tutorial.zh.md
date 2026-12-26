# 教程

中文 | [English](tutorial.md)

先按想得到的结果选一篇：从数据开始，到与已知答案对比为止，所有命令都在同一页上。其余各页按处理的先后排列，每页讲一个问题。

## 得到什么结果

| 教程 | 得到什么 | 用什么数据 |
|---|---|---|
| [相速度和群速度分布图](tutorial/velocity_maps.zh.md) | 每个周期一张图 | 测得的速度，两种波都行 |
| [瑞雷波](tutorial/rayleigh.zh.md) | 三维 Vs | 垂直分量记录，或 ZZ 互相关 |
| [Love 波](tutorial/love.zh.md) | 三维 Vsh | 两个水平分量的记录，或 TT 和 RR 互相关 |
| [瑞雷波与 Love 波联合反演](tutorial/joint.zh.md) | Vsv 和 Vsh/Vsv（径向各向异性） | 上面两种 |

## 共同步骤

每种结果都要先做这四步，两种波各做一遍。教程里给出了命令；下面几页说明每一步之后看什么、改什么。

| 步骤 | 命令 | 结果 |
|---|---|---|
| [准备输入](tutorial/0_prepare.zh.md) | `swant init` | 配置文件 |
| [清洗记录](tutorial/1_clean.zh.md) | `swant clean` | 采样时刻统一的逐日记录 |
| [互相关与叠加](tutorial/2_correlate.zh.md) | `swant cc` | 每个台对一条互相关 |
| [测量频散](tutorial/3_dispersion.zh.md) | `swant disp` | 每个台对的相速度和群速度 |

每一步都写出一个目录，里面有 `figures/`、`data/`、`log.txt` 和 `params.yaml`（所用的设置）。先看完这一步的图，再运行下一步。

## 台阵类型

| 页面 | 台站怎样分布 |
|---|---|
| [面状台阵](tutorial/areal.zh.md) | 分布在一片区域里 |
| [测线](tutorial/line.zh.md) | 排成一条线，结果是一条剖面 |
| [区域台网](tutorial/regional.zh.md) | 台间距几十公里，周期几秒以上 |

## 数据从哪里来

教程都从自己的连续记录开始。另外两种开头：

| 页面 | 什么时候用 |
|---|---|
| [读入现成的互相关](tutorial/existing_correlations.zh.md) | 手里是互相关，没有原始记录 |
| [下载公开记录](tutorial/download.zh.md) | 没有自己的记录，或者想加上固定台网 |

## 检查数据

| 页面 | 用在哪一步 | 什么时候用 |
|---|---|---|
| [水平通道的方位](howto/azimuths.zh.md) | `swant clean` 之后 | 每次使用水平分量之前 |
| [参考曲线](howto/reference.zh.md) | `swant disp` 里 | F-J 谱只在部分频带清楚，或者完全不清楚 |
| [台阵附近的噪声源](howto/noise_sources.zh.md) | `swant disp` 之后 | 有些台对在面波之前还有到时 |

## 改正

默认都不做，需要时在配置里打开。

| 页面 | 用在哪一步 | 什么时候用 |
|---|---|---|
| [噪声来自一侧](howto/noise_direction.zh.md) | `swant disp` 里 | 面状台阵，噪声大多来自一侧 |
| [第一高阶模式](howto/higher_mode.zh.md) | 第一次反演之后，`swant disp` 里 | 还有一条与基阶一样强的脊 |
| [地形](howto/topography.zh.md) | `swant disp` 和后面各步 | 坡度超过约 0.1 |
| [衰减](howto/attenuation.zh.md) | `swant inv` 里 | 地层松散、频带宽，并且已知 Q |

## 反演的选项

反演默认用相速度、按射线计算走时，下面两项设置可以改：

| 页面 | 设置 | 可用于 | 什么时候用 |
|---|---|---|---|
| [用群速度](tutorial/group_velocity.zh.md) | `inv.data: group` 或 `both` | 三维 Vs 和 Vsh，不能用于联合反演 | 相位的整周数定不下来，或者想看两种数据的结果是否一致 |
| [用波动走时](tutorial/wave_travel_times.zh.md) | `inv.travel_times: waves` | 由相速度得到的各种结果，不能与地形改正同时用 | 关心宽度在两个波长以内的构造 |

## 选择和检验模型

在 `swant inv` 之后、解释模型之前做：

| 页面 | 能知道什么 |
|---|---|
| [平滑权重](howto/smoothing_weight.zh.md) | 异常该有多强 |
| [棋盘检验](howto/checkerboard.zh.md) | 多大的构造在哪些深度能恢复 |
| [起始模型的影响](howto/starting_models.zh.md) | 速度本身有多依赖起始模型，尤其是模型底部 |
| [平均核与误差](howto/averaging_kernels.zh.md) | 每个值代表的宽度、深度范围和误差 |

## 得到结果以后

| 页面 | 用什么 |
|---|---|
| [重跑、重画与导出](tutorial/reruns.zh.md) | `swant figures`、`swant export-sac` |
| [用 Python 画自己的图](tutorial/python.zh.md) | `swant.api` |

```{toctree}
:hidden:
:caption: 得到什么结果

tutorial/velocity_maps.zh
tutorial/rayleigh.zh
tutorial/love.zh
tutorial/joint.zh
```

```{toctree}
:hidden:
:caption: 共同步骤

tutorial/0_prepare.zh
tutorial/1_clean.zh
tutorial/2_correlate.zh
tutorial/3_dispersion.zh
```

```{toctree}
:hidden:
:caption: 台阵类型

tutorial/areal.zh
tutorial/line.zh
tutorial/regional.zh
```

```{toctree}
:hidden:
:caption: 数据从哪里来

tutorial/existing_correlations.zh
tutorial/download.zh
```

```{toctree}
:hidden:
:caption: 检查数据

howto/azimuths.zh
howto/reference.zh
howto/noise_sources.zh
```

```{toctree}
:hidden:
:caption: 改正

howto/noise_direction.zh
howto/higher_mode.zh
howto/topography.zh
howto/attenuation.zh
```

```{toctree}
:hidden:
:caption: 反演的选项

tutorial/group_velocity.zh
tutorial/wave_travel_times.zh
```

```{toctree}
:hidden:
:caption: 选择和检验模型

howto/smoothing_weight.zh
howto/checkerboard.zh
howto/starting_models.zh
howto/averaging_kernels.zh
```

```{toctree}
:hidden:
:caption: 得到结果以后

tutorial/reruns.zh
tutorial/python.zh
```
