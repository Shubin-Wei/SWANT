# 测线

中文 | [English](line.md)

台站沿一条线布置，得到它正下方的一条竖直剖面，两侧的情况不知道。本页用 81 个台站、台间距 0.20 km 的测线，说明有哪些特别之处。步骤本身见[所用波型的教程](../tutorial.zh.md)。

## 特别之处

- 参考曲线沿测线变化，每个台对用它所在一段的参考（`disp.fj_window_wavelengths`）。
- 一条测线定不出噪声的方向。[噪声来自一侧的改正](../howto/noise_direction.zh.md)和[噪声源的查找](../howto/noise_sources.zh.md)需要面状台阵。
- 所有路径都沿着测线，旁边的构造会被画进剖面里。
- 长台对少，剖面深部依靠的数据很少。

## 设置

告诉 `swant init` 台站排成一条线：

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --array line
```

示例改了这几项建议值：

| 设置 | 取值 | 理由 |
|---|---|---|
| `disp.snr_min` | 5 | 每个台对都用自己那一段测线的参考 |
| `inv.grid_km` | 0.4 | 台间距的两倍；自动网格会比台站还密 |
| `inv.weight` | 0.2 | L 曲线的拐角 |

## 运行示例

| 数据 | 用时 | 内存 | 磁盘 |
|---|---|---|---|
| 合成：16 km 上 81 个台 48 小时的垂向记录；穿过三维模型的互相关 | 从互相关开始 19 分钟（8 核）；全部 30 分钟（14 核） | 0.9 GB | 2.5 GB |

```bash
bash examples/workflows/line/run.sh ../swant_line 8
```

只想从测量开始重做时，在后面再加一个词 `disp`。两个部分和写出的文件与[面状台阵的示例](areal.zh.md#运行示例)相同。

![测线示例的噪声源、台站和构造](../../examples/workflows/line/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源。(b) 第二部分的台站和构造。*

![测线示例的原始记录](../../examples/workflows/line/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿测线各台的 30 秒记录、振幅谱。*

## 与真实模型对比

![测线示例的互相关](../../examples/workflows/line/figures/3_correlations.png)

*第一部分：两个频段的互相关随台间距的排列，叠加真实的群速度到时；以及与理论波形的对比。1.5–4.5 Hz 的 r 为 0.99，0.4–1.2 Hz 为 0.64。*

![测线示例：实测与真实频散](../../examples/workflows/line/figures/4_dispersion.png)

*实测速度对真实速度，画法与面状台阵相同。*

相速度的误差中位数，由记录得到的（第一部分）为 0.19 %，穿过构造的（第二部分）为 0.21 %；群速度分别为 1.1 % 和 0.8 %。

![测线示例：真实与恢复的模型](../../examples/workflows/line/figures/5_inversion.png)

*第二部分：(a) 真实剖面，(b) 恢复的剖面，(c) 恢复的棋盘。*

| 深度（km） | 0 | 0.2 | 0.3 | 0.4 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|---|
| 与真值的相关系数 | 0.96 | 0.96 | 0.92 | 0.85 | 0.72 | 0.76 | 0.67 | 0.79 |
| 振幅恢复的比例（斜率） | 1.00 | 0.97 | 0.77 | 0.83 | 1.12 | 0.92 | 0.60 | 0.88 |

*SWANT 4.0.0。*

盆地和断裂带得到恢复。0.6–1.6 km 深的岩体没有恢复：单条测线的长路径太少，定不住这个深度上异常体的位置，它下方出现了一块高速。棋盘在这个深度仍然很好，是因为格子不随深度变化，可以用 [`--flip-depth`](../howto/checkerboard.zh.md) 检验。

## 相关页面

- [瑞雷波：三维 Vs](rayleigh.zh.md)、[Love 波：三维 Vsh](love.zh.md)
- [棋盘检验](../howto/checkerboard.zh.md)
- [适用条件](../limits.zh.md)
