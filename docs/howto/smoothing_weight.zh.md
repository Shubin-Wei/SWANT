# 选择平滑权重

中文 | [English](smoothing_weight.md)

权重 `inv.weight` 决定模型的异常有多强、边界有多清楚。`swant lcurve` 用几个权重分别反演，画出残差随模型粗糙度的变化，即 L 曲线。

![L 曲线，三个权重的模型与真值，射线与波动走时的棋盘](../../examples/methods/smoothing/figures/smoothing.png)

## 什么时候用

解释异常强弱之前，以及做棋盘检验和平均核之前，它们用的是同一个权重。只想先看看结果时，用默认的 0.15 即可。

## 怎么跑

在 `swant inv` 之后：

```bash
swant lcurve -c my.yaml
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # 自己给权重，至少三个
```

每个权重的用时与一次反演相同，默认七个。之后设好 `inv.weight`，重跑 `swant inv`。

## 看结果

`5_lcurve/figures/lcurve.png` 上，权重越大，模型越平滑，残差越大。

- 曲线有明显弯折时，红圈标出弯折处的权重，可以先用它。
- 灰点的残差和粗糙度都大于另一个权重，不要用。
- 没有明显弯折时，取残差与较小权重相近的最大权重，并比较它两边的模型。

## 注意

- 许多实际曲线没有明显弯折。这时比较几个权重的模型，只解释它们都有的构造。
- 权重的范围要够宽，既有粗糙的模型，也有过分平滑的模型。

## 相关页面

- 示例：[平滑权重与棋盘](../examples/smoothing.zh.md)
- 方法：[方法第 6 节](../methods/6_inversion.zh.md#三维直接反演)
- 选项：[参数](../parameters.zh.md#swant-lcurve)
