# 图库

中文 | [English](gallery.md)

点图可以看到生成它的命令，每个示例都有可以直接运行的脚本。平面图和剖面里，红色为低速，蓝色为高速，三角形是台站。

## 得到什么结果

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} 速度分布图
:img-top: figures/gallery/maps.png
:img-alt: 相速度与群速度分布图
:link: tutorial/velocity_maps.zh
:link-type: doc

每个周期一张相速度或群速度图，不涉及深度
:::

:::{grid-item-card} 三维 Vs
:img-top: figures/gallery/quick.png
:img-alt: 瑞雷波：三维 Vs
:link: tutorial/rayleigh.zh
:link-type: doc

用瑞雷波，垂直分量记录
:::

:::{grid-item-card} 三维 Vsh
:img-top: figures/gallery/love.png
:img-alt: Love 波：三维 Vsh
:link: tutorial/love.zh
:link-type: doc

用 Love 波，两个水平分量
:::

:::{grid-item-card} 径向各向异性
:img-top: figures/gallery/joint.png
:img-alt: 两种波联合反演：径向各向异性
:link: tutorial/joint.zh
:link-type: doc

两种波联合反演，求 Vsv 和 Vsh/Vsv
:::
::::

## 台阵类型

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 面状台阵
:img-top: figures/gallery/areal.png
:img-alt: 面状台阵
:link: tutorial/areal.zh
:link-type: doc

100 个台站，两天的记录
:::

:::{grid-item-card} 测线
:img-top: figures/gallery/line.png
:img-alt: 测线
:link: tutorial/line.zh
:link-type: doc

16 km 上 81 个台站
:::

:::{grid-item-card} 区域台网
:img-top: figures/gallery/regional.png
:img-alt: 区域台网
:link: tutorial/regional.zh
:link-type: doc

公开记录，与已发表的速度比较
:::
::::

## 检查和改正数据

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 参考曲线
:img-top: figures/gallery/reference.png
:img-alt: 参考曲线
:link: howto/reference.zh
:link-type: doc

正确的、错误的，以及取自模型的
:::

:::{grid-item-card} 台阵内的噪声源
:img-top: figures/gallery/noise_sources.png
:img-alt: 台阵内的噪声源
:link: howto/noise_sources.zh
:link-type: doc

怎样找到它，它对速度的影响
:::

:::{grid-item-card} 噪声来自一侧
:img-top: figures/gallery/noise_direction.png
:img-alt: 噪声来自一侧
:link: howto/noise_direction.zh
:link-type: doc

它造成的误差与改正
:::
::::

## 反演的选项

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 用群速度
:img-top: figures/gallery/group_velocity.png
:img-alt: 群速度参加反演
:link: tutorial/group_velocity.zh
:link-type: doc

代替相速度，或与相速度一起反演
:::

:::{grid-item-card} 用波动走时
:img-top: figures/gallery/waves.png
:img-alt: 波动走时
:link: tutorial/wave_travel_times.zh
:link-type: doc

代替射线走时，适合大小与波长相近的异常体
:::
::::

## 选择和检验模型

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 平滑权重
:img-top: figures/gallery/smoothing.png
:img-alt: 平滑权重
:link: howto/smoothing_weight.zh
:link-type: doc

L 曲线，三个权重的模型
:::

:::{grid-item-card} 平均核
:img-top: figures/gallery/resolution.png
:img-alt: 平均核
:link: howto/averaging_kernels.zh
:link-type: doc

模型的一个值是哪个范围的平均
:::
::::

## 与其他程序和自己的脚本配合

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 读入现成的互相关
:img-top: figures/gallery/existing_correlations.png
:img-alt: 读入现成的互相关
:link: tutorial/existing_correlations.zh
:link-type: doc

其他程序算出的 SAC 文件
:::

:::{grid-item-card} 用 Python 画图
:img-top: figures/gallery/python.png
:img-alt: 用 Python 画图
:link: tutorial/python.zh
:link-type: doc

一个可以复制修改的脚本
:::
::::
