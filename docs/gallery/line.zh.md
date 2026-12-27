# 测线

中文 | [English](line.md)

沿一条线布设的台站，给出线下的一张垂直剖面。步骤与教程相同，只是写配置时加 `--array line`。

![测线下方的 Vs 剖面](../figures/gallery/line.svg)

*81 个台站、间距 0.2 km 的测线下方的 Vs。低速盆地和低速断裂带的位置与[真实剖面](../validation/synthetic.zh.md#测线)一致。北段的高速体实际在 0.6–1.6 km，结果偏深。*

## 命令

```bash
swant init  -o my.yaml --raw raw --stations stations.txt --out output --array line
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
swant checker -c my.yaml --size 2.5
```

示例改了建议值中的三项：

```yaml
disp:
  snr_min: 5         # 每个台对用测线上自己那一段的参考曲线
inv:
  grid_km: 0.4       # 台站间距的两倍
  weight: 0.2        # L 曲线的拐角
```

它计算 81 个台站两天的记录，14 核 30 分钟（2.5 GB）：

```bash
bash examples/workflows/line/run.sh ../swant_line 8
```

## 说明

- 参考曲线沿测线变化，每个台对用自己那一段的（`disp.fj_window_wavelengths`）。`fj_reference.png` 画的是整条线的谱和这些曲线的中位数，两者不必完全重合。
- 全部路径都沿着测线，旁边的构造会被画进剖面里。
- 测线上看不出噪声来自哪个方向。[噪声不均匀的改正](noise_direction.zh.md)和[噪声源的查找](noise_sources.zh.md)都需要面状台阵。
- 距离长的台对很少，剖面深处依靠的数据不多。测线的[棋盘](checkerboard.zh.md)沿测线和随深度都反号，两个方向的分辨率都能检验。

[与真实剖面的对比](../validation/synthetic.zh.md#测线) · [手册](../manual/4_array_spectrum.zh.md)
