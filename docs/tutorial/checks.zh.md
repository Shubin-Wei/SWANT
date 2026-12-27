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

图案能恢复的地方，这种大小的构造可以解释。本例地表恢复了 84% 的幅度，75 km 处为 35%。图案比输入弱的地方，真实构造也会偏弱。想解释多大的构造，就用多大的格子检验，结果只对这个尺寸有效。

## 分辨长度和误差

`swant resolution` 计算模型的每个值是多大范围的平均；加上 `--errors`，还给出 Vs 的标准差。

```bash
swant resolution -c yellowstone.yaml --errors
```

![六个深度的分辨长度](../figures/tutorial/resolution_length.svg)

![沿两条剖面的分辨长度](../figures/tutorial/resolution_length_sections.svg)

*水平分辨长度：模型的每个值是多宽范围内的平均。红：短；蓝：长。*

![六个深度的 Vs 标准差](../figures/tutorial/errors.svg)

![沿两条剖面的 Vs 标准差](../figures/tutorial/errors_sections.svg)

*由实测走时的误差得到的 Vs 标准差。*

本例 40 km 以上的标准差约 1%，75 km 处局部超过 3%，因为只有最长的周期还能感受到这个深度。一个异常比分辨长度宽，又明显大于所在位置的标准差（例如两倍），才是显著的。

![几个深度的平均核](../figures/tutorial/averaging_kernels.svg)

*一个位置的平均核，每行一个深度：左为平面，右为剖面。它表示十字处的值来自哪里。*

平均核向上或向下伸得很远，说明那里构造的深度定得不准。

图库里还有两种检验：[平滑权重](../gallery/smoothing_weight.zh.md)和[起始模型](../gallery/starting_models.zh.md)。原理见[手册](../manual/7_resolution.zh.md)。
