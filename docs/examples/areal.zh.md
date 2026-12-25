# 完整的面状台阵

中文 | [English](areal.md)

100 个台、两天的记录，走完每一步，并与已知答案比较。[精度](../accuracy.zh.md)一页的数字就来自这个示例和[测线示例](line.zh.md)。

| 数据 | 用时 | 内存 | 磁盘 |
|---|---|---|---|
| 合成：100 个台 48 小时的垂向记录；穿过三维模型的互相关 | 从互相关开始 21 分钟（8 核）；全部 35 分钟（14 核） | 2.7 GB | 3.5 GB |

## 怎样运行

```bash
bash examples/workflows/areal/run.sh /path/to/work_areal 8
```

已经跑过一遍、只想用原来的记录和互相关从测量开始重做时，在后面再加一个词 `disp`。

台站是间距 1.5 km 的 10 × 10 网格，每个节点随机移动。示例分两部分：

- **第一部分，只有水平层**（`examples/scripts/models.txt`）：48 小时垂向记录，点源分布在台阵半径 3 倍的圆盘里，另加局部噪声、毛刺、缺数和一个没有记录的台（`make_waveforms.py`）。然后 `swant init`、`clean`、`cc`、`disp`，与真实曲线比较。
- **第二部分，层加构造**（构造与[快速示例](quick.zh.md#真实模型)相同）：穿过这个模型的记录需要三维波场模拟，所以同样台对的互相关直接按理论算出（`make_ccfs.py`），含基阶和第一高阶。然后 `swant disp`、`inv`、`checker --size 2.5`，与真实模型比较。

与 `swant init` 建议值不同的设置和理由在 `examples/workflows/areal/settings.yaml` 里。L 曲线没有明显拐角，SWANT 这时不推荐权重；1.0 是弯得最多的地方。重做一次（10 核 71 分钟）：

```bash
swant lcurve -c /path/to/work_areal/part2/config.yaml --weights 0.2 0.5 1 2 5
```

`run.sh` 跑完后，工作文件夹里有 `figures/`（下面五张图，`chain_figures.py` 画）、`score.txt`（误差，`score.py` 算），以及 `part1/output/`、`part2/output/` 里 SWANT 自己的结果。

## 应该看到什么

![面阵示例的噪声源、台站和构造](../../examples/workflows/areal/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源及其所在的圆盘；(b) 第二部分的台站和构造。*

![面阵示例的原始记录](../../examples/workflows/areal/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿台阵各台的 30 秒记录、振幅谱。*

![面阵示例的互相关](../../examples/workflows/areal/figures/3_correlations.png)

*第一部分：(a, b) 互相关随台间距的排列，叠加真实模型的群速度到时；(c, d) 与理论波形对比。1.5–4.5 Hz 两者一致（r 0.995）；0.4–1.2 Hz 差一些（r 0.66），因为相对这样长的波长，有些噪声源离台站太近。*

![面阵示例：实测与真实频散](../../examples/workflows/areal/figures/4_dispersion.png)

*第一部分（a、b）：每个台对的速度和真实的基阶曲线。第二部分（c、d）：每个台对、每个频率的实测值对真值；离开直线的点，许多出现在第一高阶与基阶一样强的频率上。*

![面阵示例：真实与恢复的模型](../../examples/workflows/areal/figures/5_inversion.png)

*第二部分：三个深度上真实与恢复的 Vs 扰动，以及恢复的 2.5 km 棋盘。虚线是真实构造的轮廓，细线是输入棋盘的格子。*

构造的位置都对。幅度偏小：地表恢复了约 0.8，0.5–1 km 约 0.4，1.5 km 约 0.3，因为平滑把异常摊开了；棋盘的损失与此相同。

## 哪些不能信

- 幅度：只当下限，这样的模型主要用来读位置。
- 不要以为实际情况也这么简单。第二部分的波沿直线传播，没有弯曲和散射，实际数据更难。

**相关页面**：[精度](../accuracy.zh.md) · [局限](../limits.zh.md) · [教程](../tutorial.zh.md) · [平滑权重与棋盘](smoothing.zh.md)
