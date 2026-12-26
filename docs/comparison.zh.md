# 结果对比

中文 | [English](comparison.md)

这几页把 SWANT 的结果与已知的真值、已发表的结果比较。每项比较都写明数据、做法、图和结论，对方法有利和不利的都写。点图看对应的比较。

## 合成数据与真值

数据由已知模型算出，结果可以直接放在真值旁边看。[全部比较在一页上](comparison/synthetic.zh.md)，其中还有检查、改正，以及单个步骤与精确解的比较。

### 各种结果

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} 速度分布图
:img-top: figures/gallery/maps.png
:img-alt: 速度分布图
:link: comparison/synthetic.zh.html#速度分布图
:link-type: url

0.67–2 s，相速度的相关系数 0.72–0.89，群速度 0.54–0.75
:::

:::{grid-item-card} 三维 Vs
:img-top: figures/gallery/quick.png
:img-alt: 三维 Vs
:link: comparison/synthetic.zh.html#vs-和-vsh
:link-type: url

1.5 km 以浅相关系数 0.65–0.83，振幅恢复一半到四分之三
:::

:::{grid-item-card} 三维 Vsh
:img-top: figures/gallery/love.png
:img-alt: 三维 Vsh
:link: comparison/synthetic.zh.html#vs-和-vsh
:link-type: url

0.2 km 以浅相关系数 0.82–0.83，往下 0.50–0.63
:::

:::{grid-item-card} 径向各向异性
:img-top: figures/gallery/joint.png
:img-alt: 径向各向异性
:link: comparison/synthetic.zh.html#径向各向异性
:link-type: url

0.3 km 以浅恢复了 ±10 %
:::
::::

### 反演的选项

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} 用群速度
:img-top: figures/gallery/group_velocity.png
:img-alt: 用群速度
:link: comparison/synthetic.zh.html#用群速度
:link-type: url

单用时每个深度都不如相速度
:::

:::{grid-item-card} 用波动走时
:img-top: figures/gallery/waves.png
:img-alt: 用波动走时
:link: comparison/synthetic.zh.html#用波动走时
:link-type: url

小异常体恢复 −14.9 %，用射线为 −10.9 %，真值 −15 %
:::
::::

### 更大的台阵

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} 面状台阵，100 个台
:img-top: figures/gallery/areal.png
:img-alt: 面状台阵，100 个台
:link: comparison/synthetic.zh.html#面状台阵
:link-type: url

相速度误差中位数 0.17 %，构造都能找到
:::

:::{grid-item-card} 测线，81 个台
:img-top: figures/gallery/line.png
:img-alt: 测线，81 个台
:link: comparison/synthetic.zh.html#测线
:link-type: url

相速度误差中位数 0.19 %，深处的岩体没有恢复
:::
::::

## 实测数据与已发表的结果

真值不知道，已发表的结果是另一种估计。[两项比较在一页上](comparison/published.zh.md)。

::::{grid} 2 2 4 4
:gutter: 3
:class-container: gallery

:::{grid-item-card} 美国西部：相速度
:img-top: figures/gallery/regional.png
:img-alt: 美国西部：相速度
:link: comparison/published.zh.html#美国西部相速度
:link-type: url

10–25 s 中位差 0.3–0.4 %，8 s 为 1.0 %
:::

:::{grid-item-card} 藏南：径向各向异性
:img-top: figures/gallery/tibet.png
:img-alt: 藏南：径向各向异性
:link: comparison/published.zh.html#藏南径向各向异性
:link-type: url

15–50 km 的 Vs 平均相差 2.3 % 以内；40–50 km 的各向异性正负号相反
:::
::::

## 怎样看这些数字

- **相关系数**比较的是图案：高低值的位置与真值完全一致时为 1。
- **振幅恢复的比例**是恢复的异常对真实异常的斜率。小于 1 表示异常偏弱，平滑就会这样。
- 深度和百分比只对各项比较所用的台阵和噪声成立。自己的数据用[棋盘检验](howto/checkerboard.zh.md)估计。

```{toctree}
:hidden:

comparison/synthetic.zh
comparison/published.zh
```
