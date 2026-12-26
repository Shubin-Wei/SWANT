# 81 个台站的测线

中文 | [English](line.md)

内容与[面阵示例](areal.zh.md)相同，台站换成一条测线：81 个台，间距 0.20 km。测线只给出它正下方的剖面，两侧的情况它不知道。

| 数据 | 用时 | 内存 | 磁盘 |
|---|---|---|---|
| 合成：16 km 上 81 个台 48 小时的垂向记录；穿过三维模型的互相关 | 从互相关开始 19 分钟（8 核）；全部 30 分钟（14 核） | 0.9 GB | 2.5 GB |

## 怎么跑

```bash
bash examples/workflows/line/run.sh /path/to/work_line 8
```

只想从测量开始重做时，在后面再加一个词 `disp`。两个部分、所用脚本和写出的文件与[面阵示例](areal.zh.md#怎么跑)相同；`swant init` 加了 `--array line`。不同的设置在 `examples/workflows/line/settings.yaml` 里。平滑权重 0.2 是 L 曲线的拐角。

## 结果

![测线示例的噪声源、台站和构造](../../examples/workflows/line/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源；(b) 第二部分的台站和构造。*

![测线示例的原始记录](../../examples/workflows/line/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿测线各台的 30 秒记录、振幅谱。*

![测线示例的互相关](../../examples/workflows/line/figures/3_correlations.png)

*第一部分：两个频段的互相关随台间距的排列，叠加真实的群速度到时；五个距离上与理论波形对比（1.5–4.5 Hz r 0.99，0.4–1.2 Hz r 0.64）。*

![测线示例：实测与真实频散](../../examples/workflows/line/figures/4_dispersion.png)

*实测速度对真实速度，画法与面阵相同。*

![测线示例：真实与恢复的模型](../../examples/workflows/line/figures/5_inversion.png)

*第二部分：(a) 真实剖面，(b) 恢复的剖面，(c) 恢复的棋盘。*

盆地和断裂带得到恢复，0.4 km 以浅 r 为 0.85–0.96。0.6–1.6 km 深的岩体没有恢复：单条测线的长路径太少，定不住这个深度上异常体的位置，它下方出现了一块高速。棋盘在这个深度仍然很好，是因为格子不随深度变化；可以用 [`--flip-depth`](../howto/checkerboard.zh.md) 检验。

## 相关页面

- [适用条件](../limits.zh.md)
- [用棋盘检验分辨率](../howto/checkerboard.zh.md)
