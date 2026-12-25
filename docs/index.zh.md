# SWANT 文档

中文 | [English](index.md)

SWANT（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）把台阵的连续地震记录变成三维横波速度（Vs）模型。它是一个命令行程序，面状台阵和线状测线都能用，从局部密集（节点）台阵到区域台网都适用：先计算台对间背景噪声的互相关，再从互相关中测量瑞雷（Rayleigh）波或 Love 波的相速度和群速度，最后用它们的走时反演。每一步都写出设置、日志、结果和图，检查之后再做下一步。

![SWANT 处理流程](figures/workflow.zh.png)

*合成面阵上的处理流程。上两排是四个主要步骤，分别画一个台对和所有台对（黑线为真实曲线）；下排是可选的步骤：L 曲线、2.5 km 棋盘、平均核、与 Love 波的联合反演（取自[联合反演示例](../examples/README.zh.md#jointvsv-与-vshvsv)）。c、U 为相速度和群速度，dVs 为 Vs 扰动。*

## 从哪里看起

| 想做什么 | 看哪里 |
|---|---|
| 安装程序 | [安装](installation.zh.md) |
| 没有自己的数据，先花几分钟跑一遍 | [快速开始](quickstart.zh.md) |
| 一步一步处理自己的台阵 | [教程](tutorial.zh.md) |
| 查某个设置，或它为什么取这个默认值 | [参数](parameters.zh.md) |
| 准备输入文件，或读懂结果文件 | [输入与输出文件](files.zh.md) |
| 弄清每一步算的是什么、能信到什么程度 | [方法](methods.zh.md) |
| 在 Python 里调用各步 | [Python 接口](api.zh.md) |
| 看结果与真值的对比 | [示例图库](gallery.zh.md) |

## 命令一览

| 命令 | 用途 | 结果目录 |
|---|---|---|
| `swant download`（选做） | 从公开数据中心下载连续记录、仪器响应和台站表 | 由 `-o` 指定 |
| `swant clean` | 匹配台站、按日清洗及降采样 | `1_clean` |
| `swant orient`（可选） | 相互核对水平通道的方位角 | `5_orientation` |
| `swant cc` | 计算台对互相关并叠加 | `2_cc` |
| `swant disp` | 测量频散（波速随频率变化）并质控 | `3_disp` |
| `swant inv` | 用走时反演三维 Vs 模型 | `4_inv` |
| `swant lcurve`（选做） | 检查拟合和平滑程度的折中 | `5_lcurve` |
| `swant resolution`（选做） | 平均核：模型每一点是多宽、多厚范围内的平均 | `5_resolution` |
| `swant checker` | 检验不同尺度结构的恢复能力 | `5_checker_<size>km` |

另有两个选做的命令：`swant joint` 把瑞雷波和 Love 波放在一起反演（结果在 `5_joint`），`swant export-sac` 把叠加后的互相关写成 SAC 文件。

```{toctree}
:hidden:
:caption: 入门

installation.zh
quickstart.zh
```

```{toctree}
:hidden:
:caption: 背景噪声基础

1. 从噪声到面波 <basics/1_noise_to_waves.zh>
2. 面波与深度 <basics/2_surface_waves.zh>
3. 相速度和群速度 <basics/3_phase_and_group.zh>
4. 噪声不均匀 <basics/4_uneven_noise.zh>
5. 由频散到横波速度 <basics/5_dispersion_to_vs.zh>
6. 分辨率与棋盘 <basics/6_resolution.zh>
7. 台阵设计 <basics/7_array_design.zh>
```

```{toctree}
:hidden:
:caption: 教程

总览 <tutorial.zh>
tutorial/0_prepare.zh
tutorial/1_clean.zh
tutorial/2_correlate.zh
tutorial/3_dispersion.zh
tutorial/4_inversion.zh
tutorial/5_resolution.zh
tutorial/6_reruns.zh
```

```{toctree}
:hidden:
:caption: 选做专题

从数据中心下载 <tutorial/download.zh>
用现成的互相关 <tutorial/existing_correlations.zh>
噪声源不均匀 <tutorial/noise_direction.zh>
更新参考曲线 <tutorial/reference_update.zh>
选择平滑权重 <tutorial/smoothing_weight.zh>
Love 波 <tutorial/love_waves.zh>
联合反演 <tutorial/joint_inversion.zh>
```

```{toctree}
:hidden:
:caption: 查阅

parameters.zh
init_rules.zh
files.zh
api.zh
```

```{toctree}
:hidden:
:caption: 方法

总览 <methods.zh>
1. 噪声互相关 <methods/1_principle.zh>
2. 数据清洗 <methods/2_cleaning.zh>
3. 互相关与叠加 <methods/3_correlation.zh>
3b. 台阵内外的噪声源 <methods/3b_noise_sources.zh>
4. 参考曲线 <methods/4_reference.zh>
5. 相速度和群速度 <methods/5_dispersion.zh>
5b. Love 波 <methods/5b_love_waves.zh>
6. 三维反演 <methods/6_inversion.zh>
6b. 联合反演 <methods/6b_joint_inversion.zh>
6c. 速度分布图 <methods/6c_period_maps.zh>
7. 分辨率 <methods/7_resolution.zh>
8. 局限 <methods/8_limits.zh>
9. 准确度 <methods/9_accuracy.zh>
10. 检验到什么程度 <methods/10_tests.zh>
references.zh
```

```{toctree}
:hidden:
:caption: 示例

gallery.zh
```
