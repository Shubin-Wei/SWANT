# 示例图库

中文 | [English](gallery.md)

每个示例一张图，点开是它的说明页，有命令、用时和哪些不能信。除区域台网是实测数据外，其余都是合成数据，真实模型已知。Vs 的平面图和剖面里，红色慢、蓝色快，三角形是台站。

## 第一个模型，以及能信到什么程度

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

:::{grid-item-card} 平均核
:img-top: ../examples/methods/resolution/figures/resolution.png
:img-alt: 平均核
:link: examples/resolution.zh
:link-type: doc

模型里的一个值代表什么。
:::

:::{grid-item-card} 平滑权重与棋盘
:img-top: ../examples/methods/smoothing/figures/smoothing.png
:img-alt: 平滑权重与棋盘
:link: examples/smoothing.zh
:link-type: doc

L 曲线，三个权重与真值，射线与波动走时。
:::
::::

## 测量

::::{grid} 1 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 噪声主要来自一侧
:img-top: ../examples/methods/noise_direction/figures/noise_direction.png
:img-alt: 噪声主要来自一侧
:link: examples/noise_direction.zh
:link-type: doc

速度会偏多少，以及怎样改正。
:::

:::{grid-item-card} 台阵内有噪声源
:img-top: ../examples/methods/noise_sources/figures/noise_sources.png
:img-alt: 台阵内有噪声源
:link: examples/noise_sources.zh
:link-type: doc

找到它，以及它对速度的影响。
:::

:::{grid-item-card} 参考曲线
:img-top: ../examples/methods/reference/figures/reference.png
:img-alt: 参考曲线
:link: examples/reference.zh
:link-type: doc

对的、错的、由模型算的。
:::

:::{grid-item-card} 读入现成的互相关
:img-top: ../examples/methods/existing_correlations/figures/existing_correlations.png
:img-alt: 读入现成的互相关
:link: examples/existing_correlations.zh
:link-type: doc

SAC 文件，符号对和错的结果。
:::
::::

## 分布图与模型

::::{grid} 1 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 相速度分布图
:img-top: ../examples/methods/maps/figures/maps.png
:img-alt: 相速度分布图
:link: examples/maps.zh
:link-type: doc

每个周期一张图，附分辨率。
:::

:::{grid-item-card} 群速度参加反演
:img-top: ../examples/methods/group_velocity/figures/group_velocity.png
:img-alt: 群速度参加反演
:link: examples/group_velocity.zh
:link-type: doc

只用相速度、只用群速度、两者都用。
:::

:::{grid-item-card} 与波长差不多大的异常体
:img-top: ../examples/methods/waves/figures/waves.png
:img-alt: 与波长差不多大的异常体
:link: examples/waves.zh
:link-type: doc

射线走时与波动走时。
:::

:::{grid-item-card} Love 波与 Vsh
:img-top: ../examples/methods/love/figures/love.png
:img-alt: Love 波与 Vsh
:link: examples/love.zh
:link-type: doc

用两个水平通道。
:::

:::{grid-item-card} Vsv 与 Vsh/Vsv
:img-top: ../examples/methods/joint/figures/joint.png
:img-alt: Vsv 与 Vsh/Vsv
:link: examples/joint.zh
:link-type: doc

瑞雷波与 Love 波一起反演。
:::

:::{grid-item-card} 用 Python 画自己的图
:img-top: ../examples/methods/python/figures/my_figure.png
:img-alt: 用 Python 画自己的图
:link: examples/python.zh
:link-type: doc

一个供复制的脚本。
:::
::::

## 完整示例

::::{grid} 1 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 区域台网的公开记录
:img-top: ../examples/workflows/regional/figures/comparison.png
:img-alt: 区域台网的公开记录
:link: examples/regional.zh
:link-type: doc

实测数据，与已发表的相速度比较。
:::

:::{grid-item-card} 完整的面状台阵
:img-top: ../examples/workflows/areal/figures/5_inversion.png
:img-alt: 完整的面状台阵
:link: examples/areal.zh
:link-type: doc

100 个台，48 小时记录。
:::

:::{grid-item-card} 完整的测线
:img-top: ../examples/workflows/line/figures/5_inversion.png
:img-alt: 完整的测线
:link: examples/line.zh
:link-type: doc

16 km 上 81 个台。
:::
::::

```{toctree}
:hidden:

examples/quick.zh
examples/resolution.zh
examples/smoothing.zh
examples/noise_direction.zh
examples/noise_sources.zh
examples/reference.zh
examples/existing_correlations.zh
examples/maps.zh
examples/group_velocity.zh
examples/waves.zh
examples/love.zh
examples/joint.zh
examples/python.zh
examples/regional.zh
examples/areal.zh
examples/line.zh
```
