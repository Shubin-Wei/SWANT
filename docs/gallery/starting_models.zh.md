# 起始模型

中文 | [English](starting_models.md)

反演从起始模型出发，逐步改进，直到拟合走时。数据约束弱的地方，结果会停在起始模型附近。`swant starts` 用另外三个起始模型反演同一份数据。

![起始模型和最终模型](../figures/gallery/starting_models.svg)

*左：四个起始模型。右：各个最终模型的平均速度随深度的变化，颜色与左图对应。几条线靠拢的深度，由数据决定。*

## 命令

```bash
swant starts -c my.yaml                  # 在 swant inv 之后
swant starts -c my.yaml --change 20      # 快慢各 20 %，默认 10 %
```

用时约为三次反演。另外三个起始模型是：快 10 %、慢 10 %，以及从地表速度到半空间速度的一条直线。数值，包括反演前后四个模型之间的标准差，在 `5_starts/data/starts.csv`，拟合差在 `fits.csv`。

## 说明

- 半空间的速度不参加反演，所以几条线在模型底部附近会分开。
- 某个最终模型的拟合明显比其他的差，说明它还没有收敛，只比较其余几个。
- 给出的是整个深度的值，不能说明平面上哪里更可靠。
- Fang 等（2015）、Xie 等（2021）用过这种检验，Foti 等（2018）推荐使用（[参考文献](../references.zh.md)）。

[手册](../manual/6_inversion.zh.md) · [选项](../commands.zh.md#swant-starts)
