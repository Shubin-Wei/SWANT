# 平均核：模型里的一个值代表什么

中文 | [English](resolution.md)

层析模型里没有哪个值只属于一个点，它是一片体积内的平均。`swant resolution` 把这片体积（平均核）逐个节点算出来。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的结果 | 20 秒 | 0.6 GB | 3 MB |

## 怎样运行

做完快速示例后，对它的工作文件夹运行：

```bash
bash examples/methods/resolution/run.sh /path/to/quick 8
```

## 应该看到什么

![平均核，以及用平均核平均后的真实模型](../../examples/methods/resolution/figures/resolution.png)

*(a, b) 十字处 0.4 km 深节点的平均核：平面图（沿深度求和）和剖面，颜色是权重，最大处为 1。(d, e) 同一位置 1 km 深的节点。灰线是构造的轮廓。(c) 十字处的 Vs。(f) 平均核的厚度和宽度，取全部节点的中位数。*

SWANT 自己的图和全部节点的表在 `output/5_resolution/`。

0.4 km 深的值是约 0.5 km 厚度内的平均；1 km 深的值是 2 km 以上厚度内的平均，因此模型说不清这个深度上的构造从哪里开始、到哪里结束。(c) 是核对：把真实模型用平均核平均后，除最后一个节点外，与 SWANT 的结果相差在 0.07 km/s 以内，尽管两者都与真实的分层不同。

## 哪些不能信

这里 0.8 km 以下不要解释单独的一层；最后一个节点（2 km）也不要解释，它还包含了更深处的影响。

**相关页面**：[看模型的每个值是哪个范围的平均](../howto/averaging_kernels.zh.md) · [方法第 7 节](../methods/7_resolution.zh.md) · [平滑权重与棋盘](smoothing.zh.md)
