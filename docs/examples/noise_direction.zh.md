# 噪声主要来自一侧

中文 | [English](noise_direction.md)

这里的能量大部分来自西南方。示例给出它让相速度偏了多少，以及 `disp.direction_correction` 能改回多少。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的互相关（SAC 文件），36 个台，按理论算出 | 1.5 分钟 | 0.5 GB | 0.05 GB |

## 怎么跑

```bash
bash examples/methods/noise_direction/run.sh /path/to/noise_direction 8
```

地下用[快速示例](quick.zh.md#真实模型)的水平层，不加构造，这样路径朝哪个方向只影响它遇到的噪声。噪声来自远处，能量随方位变化：240° 方向有一个峰，宽 25°（一倍标准差），其余方向是峰值的五分之一。`make_correlations.py` 按理论算出这种噪声的互相关。脚本测两遍速度，一遍不改正，一遍改正。

## 结果

![噪声能量随方位的分布；改正前后相速度误差随路径方位的变化](../../examples/methods/noise_direction/figures/noise_direction.png)

*(a) 各方位来的能量，1 是平均值；蓝色是 `swant disp` 估计的，取各频率的中位数和 16–84 %。(b, c) 相速度误差随路径方位的变化，中位数和 16–84 %，分别是短路径和长路径。点线是噪声来的方位。*

处理自己的数据时，看 `2_cc/figures/noise_direction.png` 上有没有 (a) 这样偏在一侧的分布。

- 误差的正负随路径方位变化 (b)，在平面图上会像构造或各向异性。
- 长 2–3 个波长的路径，各方位误差的中位数改正前为 −1.05 至 +0.57 %，改正后为 −0.67 至 +0.16 %。
- 长 4.5–7 个波长的路径，改正前后都约为 0.2 % (c)，几乎不需要改正。

## 相关页面

- [改正噪声来向不均匀](../howto/noise_direction.zh.md)
- [方法第 5 节](../methods/5_dispersion.zh.md)
- [基础知识第 4 章](../basics/4_uneven_noise.zh.md)
