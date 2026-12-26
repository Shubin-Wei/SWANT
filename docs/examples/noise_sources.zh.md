# 台阵内的噪声源

中文 | [English](noise_sources.md)

在快速示例的记录里加一个位于台阵内部的噪声源，它一直不停，占记录能量的 20 %。示例用 `swant sources` 找出它，并给出它对相速度的影响。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的 10 Hz 垂向记录，36 个台；与[快速示例](quick.zh.md)的结果比较 | 3 分钟 | 0.5 GB | 0.3 GB |

## 怎么跑

做完快速示例后运行：

```bash
bash examples/methods/noise_sources/run.sh /path/to/quick /path/to/noise_sources 8
```

## 结果

![搜索噪声源的结果；没有和有噪声源时相速度的误差](../../examples/methods/noise_sources/figures/noise_sources.png)

*(a) 假设噪声源在某一点时，能把互相关解释得多好；圆圈是真实位置，叉是找到的位置。(b) 所有台对相速度的误差，中位数和 5–95 %：没有噪声源（快速示例）与有噪声源。*

SWANT 自己画的图是 `output/5_sources/figures/sources.png`。

- 找到的位置距真实的源 0.27 km，与 3.5 km 的波长相比很小。
- `affected_paths.csv` 列出 255 条路径中有 250 条受影响。
- 相速度误差的中位数由 0.59 % 升到 1.29 %，有些值偏得多得多 (b)。遇到这样的数据，应换用没有这个源的时段，或去掉受影响的路径。

## 相关页面

- [找出台阵附近的噪声源](../howto/noise_sources.zh.md)
- [方法第 3b 节](../methods/3b_noise_sources.zh.md)
- [噪声主要来自一侧](noise_direction.zh.md)
