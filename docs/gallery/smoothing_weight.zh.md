# 平滑权重

中文 | [English](smoothing_weight.md)

`inv.weight` 决定模型有多平滑。`swant lcurve` 用几个权重分别反演，画出拟合差随模型粗糙度的变化，即 L 曲线。

![几个权重的拟合差和模型粗糙度](../figures/gallery/smoothing_weight.svg)

*走时的拟合差随模型粗糙度的变化，数字是权重，红色的是正在使用的。权重越大，模型越平滑，拟合差越大。*

## 命令

```bash
swant lcurve -c my.yaml                                 # 在 swant inv 之后
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # 自己给定，至少三个
```

每个权重做一次反演，默认七个。选定之后重新反演：

```yaml
inv:
  weight: 0.15
```

```bash
swant inv -c my.yaml
```

示例把几个权重的模型与真实模型比较（8 核 9 分钟）：

```bash
bash examples/methods/smoothing/run.sh ../swant_quick ../swant_smoothing 8
```

## 说明

- 曲线有明显拐角时，`log.txt` 会写出拐角处的权重，可以先用这个值。
- 没有拐角时，取拟合仍与小权重接近的最大权重。
- 在所选权重附近各个模型里都出现的构造，可以解释。
- [棋盘](checkerboard.zh.md)和[平均核](averaging_kernels.zh.md)都要用到权重，所以先定权重。

[手册](../manual/6_inversion.zh.md) · [选项](../commands.zh.md#swant-lcurve)
