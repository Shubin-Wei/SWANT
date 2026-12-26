# SWANT

中文 | [English](index.md)

SWANT（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）把台阵的连续地震记录变成三维横波速度（Vs）模型，每一步一条命令。

::::{div} home-buttons
:::{button-ref} quickstart.zh
:ref-type: doc
:color: primary

快速上手
:::
:::{button-ref} gallery.zh
:ref-type: doc
:color: primary
:outline:

示例图库
:::
::::

:::{div} home-figure
![合成台阵的真实 Vs 与反演结果：0.3 km 深的平面图和一条剖面](figures/home.png)

*答案已知的检验：100 台，约 14 × 14 km。左为真实模型，右为反演结果；红色比周围慢，蓝色比周围快。盆地、断裂带和深部的高速体都在原来的位置上，但边界变模糊，幅度也变小（[这个示例](examples/areal.zh.md)、[准确度](accuracy.zh.md)）。*
:::

::::{grid} 1 2 4 4
:gutter: 3
:class-container: home-entries

:::{grid-item-card} 第一次用
:link: quickstart.zh
:link-type: doc

装好以后，用一天的噪声约三分钟做出一个模型。
:::

:::{grid-item-card} 学基础
:link: basics.zh
:link-type: doc

噪声里为什么有波，面波能看到什么，成像受什么限制。
:::

:::{grid-item-card} 处理自己的数据
:link: tutorial.zh
:link-type: doc

一步一页：运行什么命令，看哪些图，不对劲时怎么办。
:::

:::{grid-item-card} 查参数
:link: parameters.zh
:link-type: doc

每个设置的默认值，以及为什么取这个值。
:::
::::

## 从记录到模型

:::{div} home-steps
| 步骤 | 命令 | 得到什么 |
|---|---|---|
| [准备](tutorial/0_prepare.zh.md) | `swant init` | 配置文件，里面已填好建议值 |
| [清洗](tutorial/1_clean.zh.md) | `swant clean` | 干净的逐日记录和台站图 |
| [互相关](tutorial/2_correlate.zh.md) | `swant cc` | 所有台对之间的波 |
| [测频散](tutorial/3_dispersion.zh.md) | `swant disp` | 每个台对的相速度和群速度 |
| [反演](tutorial/4_inversion.zh.md) | `swant inv` | 三维 Vs 模型：平面图、剖面和数据表 |
| [检验](tutorial/5_resolution.zh.md) | `swant checker`、`swant resolution` | 哪些深度上的哪些构造可信 |
:::

每一步都写出设置、日志、结果和图，检查之后再做下一步。面状台阵和测线都能用，从局部密集（节点）台阵到区域台网都适用。Love 波、径向各向异性、速度图、噪声源等见[方法怎么用](howto.zh.md)；全部命令见[参数](parameters.zh.md#命令行选项)。

## 示例

::::{grid} 1 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 从原始记录到三维模型
:img-top: ../examples/quick/figures/quick.png
:img-alt: 从原始记录到三维模型
:link: examples/quick.zh
:link-type: doc

36 个台一天的记录，四个主要步骤。
:::

:::{grid-item-card} 台阵内有噪声源
:img-top: ../examples/methods/noise_sources/figures/noise_sources.png
:img-alt: 台阵内有噪声源
:link: examples/noise_sources.zh
:link-type: doc

找到它，以及它对速度的影响。
:::

:::{grid-item-card} 完整的测线
:img-top: ../examples/workflows/line/figures/5_inversion.png
:img-alt: 完整的测线
:link: examples/line.zh
:link-type: doc

16 km 上 81 个台。
:::
::::

[示例图库](gallery.zh.md)里有全部示例。

```{toctree}
:hidden:
:caption: 入门

installation.zh
quickstart.zh
```

```{toctree}
:hidden:
:caption: 使用指南

tutorial.zh
gallery.zh
howto.zh
basics.zh
```

```{toctree}
:hidden:
:caption: 参考

parameters.zh
files.zh
api.zh
methods.zh
reliability.zh
```

```{toctree}
:hidden:
:caption: 帮助与开发

troubleshooting.zh
changelog.zh
contributing.zh
citing.zh
```
