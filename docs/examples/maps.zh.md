# 相速度分布图

中文 | [English](maps.md)

`swant maps` 把每个周期的走时单独反演成一张速度图，不涉及深度。示例把快速示例的图与真实的图放在一起比较。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的测量结果 | 40 秒 | 0.4 GB | 2 MB |

## 怎么跑

做完快速示例后，对它的工作文件夹运行：

```bash
bash examples/methods/maps/run.sh /path/to/quick 8
```

## 结果

![三个周期真实的和恢复的相速度图，以及它们的分辨率](../../examples/methods/maps/figures/maps.png)

*(a–c) 三个周期的真实相速度，相对中位数的百分比。(d–f) `swant maps` 的结果。(g–i) 分辨率：图上一个值是多宽范围内的平均。*

SWANT 自己画的图在 `output/5_maps/figures/`。

- 相邻周期的图相似，变化是渐变的。周期变长时盆地逐渐消失，因为波长更长的波感应到盆地以下。
- 0.67–2 s 的图与真值的相关系数为 0.72–0.89，恢复了 56–73 % 的幅度。
- (g–i) 中的空白处没有射线能分辨，台阵内部也会有：短周期的首到波绕过了低速盆地。

## 相关页面

- [画相速度和群速度分布图](../howto/velocity_maps.zh.md)
- [方法第 6c 节](../methods/6c_period_maps.zh.md)
- [区域台网](regional.zh.md)
