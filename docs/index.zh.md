# SWANT

中文 | [English](index.md)

SWANT（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）把台阵的连续地震记录变成三维横波速度（Vs）模型，每一步一条命令。

![合成台阵的真实 Vs 与反演结果：0.3 km 深的平面图和一条剖面](figures/home.png)

*答案已知的检验：100 台，约 14 × 14 km。左为真实模型，右为反演结果；红色比周围慢，蓝色比周围快。盆地、断裂带和深部的高速体都在原来的位置上，但边界变模糊，幅度也变小（[这个示例](examples/areal.zh.md)、[准确度](accuracy.zh.md)）。*

::::{grid} 1 2 2 2
:gutter: 3

:::{grid-item-card} 第一次用
:link: quickstart.zh
:link-type: doc

装好以后，用一天的噪声约三分钟做出一个模型。
:::

:::{grid-item-card} 学基础
:link: basics/1_noise_to_waves.zh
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

| 步骤 | 命令 | 得到什么 |
|---|---|---|
| [准备](tutorial/0_prepare.zh.md) | `swant init` | 配置文件，里面已填好建议值 |
| [清洗](tutorial/1_clean.zh.md) | `swant clean` | 干净的逐日记录和台站图 |
| [互相关](tutorial/2_correlate.zh.md) | `swant cc` | 所有台对之间的波 |
| [测频散](tutorial/3_dispersion.zh.md) | `swant disp` | 每个台对的相速度和群速度 |
| [反演](tutorial/4_inversion.zh.md) | `swant inv` | 三维 Vs 模型：平面图、剖面和数据表 |
| [检验](tutorial/5_resolution.zh.md) | `swant checker`、`swant resolution` | 哪些深度上的哪些构造可信 |

每一步都写出设置、日志、结果和图，检查之后再做下一步。面状台阵和测线都能用，从局部密集（节点）台阵到区域台网都适用。Love 波、径向各向异性、速度图、噪声源等见[方法怎么用](howto.zh.md)；全部命令见[参数](parameters.zh.md#命令行选项)。

```{toctree}
:hidden:
:caption: 入门

installation.zh
quickstart.zh
troubleshooting.zh
```

```{toctree}
:hidden:
:glob:
:caption: 背景噪声基础

basics/*
```

```{toctree}
:hidden:
:caption: 使用

tutorial.zh
howto.zh
```

```{toctree}
:hidden:
:glob:
:caption: 示例

gallery.zh
examples/quick.zh
examples/*
```

```{toctree}
:hidden:
:caption: 参考

parameters.zh
init_rules.zh
files.zh
api.zh
methods.zh
references.zh
```

```{toctree}
:hidden:
:caption: 检验与局限

tests.zh
accuracy.zh
limits.zh
```

```{toctree}
:hidden:
:caption: 参与

contributing.zh
changelog.zh
citing.zh
```
