# 台阵内有噪声源

中文 | [English](noise_sources.md)

在快速示例的记录里加一个位于台阵内部的噪声源，它一直不停，占记录能量的 20 %。示例用 `swant sources` 找出它，并给出它对相速度的影响。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的 10 Hz 垂向记录，36 个台；与[快速示例](quick.zh.md)的结果比较 | 3 分钟 | 0.5 GB | 0.3 GB |

## 怎样运行

做完快速示例后运行：

```bash
bash examples/methods/noise_sources/run.sh /path/to/quick /path/to/noise_sources 8
```

## 应该看到什么

![搜索噪声源的结果；没有和有噪声源时相速度的误差](../../examples/methods/noise_sources/figures/noise_sources.png)

*(a) 假设噪声源在某一点时，能把互相关解释得多好；圆圈是真实位置，叉是找到的位置。(b) 所有台对相速度的误差，中位数和 5–95 %：没有噪声源（快速示例）与有噪声源。*

SWANT 自己的图是 `output/5_sources/figures/sources.png`；旁边的 `sources.csv` 和 `affected_paths.csv` 是位置和受影响的台对。

- 找到的位置离真实位置 0.27 km，不到这个频段波长（3.5 km）的十分之一。它的比值是 2.66，远高于界限 1.11；没有局部噪声源时，比值在界限以下。
- 255 条路径里有 250 条被列为受影响：受损的是整个测量，不是少数几个台对。
- 相速度变差：误差中位数翻了一倍，从 0.59 % 到 1.29 %，大的误差增加得更多。95 % 的值，没有噪声源时误差在 2.2 % 以内，有噪声源时要到 23 %（b）。

## 哪些不能信

- 受影响路径上的速度。`swant sources` 什么都不改，既不改正互相关，也不改正速度。
- 不能因为图上没有叉，就说没有局部噪声源。弱的源常常找不到（[有多常见](../methods/3b_noise_sources.zh.md)）。
- 位置的精度不会比叉周围那块亮斑更好。

**相关页面**：[找出台阵附近的噪声源](../howto/noise_sources.zh.md) · [方法第 3b 节](../methods/3b_noise_sources.zh.md) · [噪声主要来自一侧](noise_direction.zh.md)
