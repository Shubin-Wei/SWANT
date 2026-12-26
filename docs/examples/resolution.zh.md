# 平均核

中文 | [English](resolution.md)

层析模型里没有哪个值只属于一个点，它是一片体积内的平均。`swant resolution` 把这片体积（平均核）逐个节点算出来。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的结果 | 20 秒 | 0.6 GB | 3 MB |

## 怎么跑

做完快速示例后，对它的工作文件夹运行：

```bash
bash examples/methods/resolution/run.sh /path/to/quick 8
```

## 结果

![平均核，以及用平均核平均后的真实模型](../../examples/methods/resolution/figures/resolution.png)

*(a, b) 十字处 0.4 km 深节点的平均核：平面图（沿深度求和）和剖面，颜色是权重，最大处为 1。(d, e) 同一位置 1 km 深的节点。灰线是构造的轮廓。(c) 十字处的 Vs。(f) 平均核的厚度和宽度，取全部节点的中位数。*

SWANT 自己画的图和全部节点的表在 `output/5_resolution/`。

- 0.4 km 的值平均了约 0.5 km 厚的范围，1 km 的值平均了 2 km 以上，所以从模型看不出 1 km 深处的构造从哪里开始、到哪里结束。
- (c) 中，真实模型按平均核平均以后与 SWANT 的模型一致。与钻孔比较时也应这样做。

## 相关页面

- [看模型的每个值平均了哪个范围](../howto/averaging_kernels.zh.md)
- [方法第 7 节](../methods/7_resolution.zh.md)
- [平滑权重与棋盘](smoothing.zh.md)
