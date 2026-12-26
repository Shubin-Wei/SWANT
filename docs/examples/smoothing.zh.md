# 平滑权重

中文 | [English](smoothing.md)

平滑该多强？台阵能看清多小的构造？示例用快速示例的数据回答这两个问题。它的真实模型已知，所以也能看出 L 曲线和棋盘这两种常用检验说明了什么、说明不了什么。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的测量结果 | 9 分钟 | 0.6 GB | 0.3 GB |

## 怎么跑

做完快速示例后运行：

```bash
bash examples/methods/smoothing/run.sh /path/to/quick /path/to/smoothing 8
```

它用六个权重跑 `swant lcurve`；在快速示例默认的 0.15 之外，再用 0.02 和 1 各跑一次 `swant inv`；`swant checker --size 3` 跑两次，一次用射线走时，一次加 `--waves` 用波动走时。

## 结果

![L 曲线，三个权重的模型与真值，射线与波动走时的棋盘](../../examples/methods/smoothing/figures/smoothing.png)

*(a) 六个权重的残差与粗糙度。(b) 三个权重的模型与真值的相关系数。(c) 3 km 棋盘在各深度恢复的比例，射线与波动走时。(d–g) 0.4 km 深真实的 Vs 扰动，以及三个权重的模型。*

- L 曲线 (a) 没有明显弯折，SWANT 就不标出权重。这很常见，这时应比较几个模型，如 (e–g)。
- 权重 0.02 留下许多小斑块 (e)，权重 1 去掉了大部分幅度 (g)，默认的 0.15 在这里最接近真值。别的数据适合多大的权重，取决于它的误差和地下情况。
- 棋盘 (c) 在 1 km 以浅，按射线和按波计算的结果一致。再往下，波长比格子还大，按射线计算的结果偏好。

## 相关页面

- [选择平滑权重](../howto/smoothing_weight.zh.md)
- [用棋盘检验分辨率](../howto/checkerboard.zh.md)
- [方法第 6 节](../methods/6_inversion.zh.md)
- [方法第 7 节](../methods/7_resolution.zh.md)
- [基础知识第 6 章](../basics/6_resolution.zh.md)
