# 6. 检验模型

中文 | [English](checks.md)

解释一个构造之前，要回答两个问题：它是否大到这个台阵看得见？它是否比那里 Vs 的误差大？

## 棋盘

`swant checker` 把地下换成已知的快慢相间的格子，沿同样的路径计算走时，加上噪声，再反演回来。

```bash
swant checker -c yellowstone.yaml --size 150
```

![输入图案和几个深度上恢复的棋盘](../figures/tutorial/checker.svg)

*第一张：输入的图案，格子宽 150 km。其余：几个深度上恢复的图案。*

图案能恢复的地方，路径的密度足以分辨这种大小的构造。本例地表恢复了 85% 的幅度，75 km 处为 35%。图案比输入弱的地方，真实构造也会偏弱。想解释多大的构造，就用多大的格子检验，结果只对这个尺寸有效。

这个检验按射线计算，所以还有一个限制：无论检验结果如何，窄于约一个波长的构造都会偏弱。周期 6.7 s 时波长约 20 km，50 s 时约 190 km。

## 分辨长度和误差

`swant resolution` 计算模型的每个值是多大范围的平均；加上 `--errors`，还给出 Vs 的标准差。

```bash
swant resolution -c yellowstone.yaml --errors
```

![六个深度的分辨长度](../figures/tutorial/resolution_length.svg)

![沿两条剖面的分辨长度](../figures/tutorial/resolution_length_sections.svg)

*水平分辨长度：拟合平均核的高斯函数的两倍标准差。红：短；蓝：长。*

![六个深度的 Vs 标准差](../figures/tutorial/errors.svg)

![沿两条剖面的 Vs 标准差](../figures/tutorial/errors_sections.svg)

*Vs 的标准差，包括走时的离散，以及反演中各项假定带来的误差：Vp、节点之间 Vs 的变化、最深节点以下的 Vs。*

分辨长度不是能完全恢复的宽度。单个构造与分辨长度一样宽时，保留约一半的幅度；宽一倍时，大部分幅度都在。棋盘的格子快慢相邻、互相抵消，与分辨长度一样宽时剩不到十分之一，宽一倍时剩一半左右。

一个异常要同时满足以下条件才是显著的：比分辨长度宽，也比能到达该深度的波的一个波长宽，并且明显大于所在位置的标准差（例如两倍）。本例 40 km 以上的标准差约 1%；75 km 处中位数为 2.7%，局部超过 3%，主要因为最深节点以下的 Vs 未知。

![几个深度的平均核](../figures/tutorial/averaging_kernels.svg)

*一个位置的平均核，每行一个深度：左为平面，右为剖面。它表示十字处的值来自哪里。*

平均核向上或向下伸得很远，说明那里构造的深度定得不准。

图库里还有两种检验：[平滑权重](../gallery/smoothing_weight.zh.md)和[起始模型](../gallery/starting_models.zh.md)。原理见[手册](../manual/7_resolution.zh.md)。
