# 互相关

中文 | [English](correlation.md)

## 噪声方向

对于面阵，`swant cc` 会画出噪声的来向和慢度（`output/2_cc/figures/noise_direction.png`）。用这张图查看噪声的来向是否足够多，以及哪些周期有面波。

![噪声能量随方向和慢度的分布](../figures/regional/noise_direction.svg)

*噪声能量随来向和慢度的分布。92 个台站，三个月。*

- **慢度与面波相符的圆环**：噪声来自许多方向。圆环的一侧可以更强。
- **一小段圆弧**：噪声几乎都来自一侧，应当对相速度作改正（[单侧噪声](dispersion.zh.md#单侧噪声)）。
- **靠近中心的亮点**：近于垂直入射的体波，或各台共有的信号。测量时应避开这个频带。
- **没有圆环**：台间距对这个频带来说太大，或者其中没有面波。

## 台阵附近的噪声源

互相关函数中，V 形两支之间出现其他到时，说明台阵附近可能有工厂、道路或瀑布等噪声源，这时使用 `swant sources`。它给出噪声源的位置，并列出受影响的台对。

```bash
swant sources -c my.yaml        # 在 swant disp 之后；用于面阵的瑞雷波
```

![每个位置的噪声源对互相关函数的解释程度](../figures/features/noise_sources.svg)

*合成台阵：每个位置的噪声源对互相关函数的解释程度，相对于最佳位置。星号：找到的噪声源，与真实位置相距 0.27 km，波长为 3.5 km。*

结果在 `output/5_sources/data/`：`sources.csv` 是噪声源的位置，`affected_paths.csv` 列出噪声源的波先于直达波到达的台对。

找到噪声源以后：

- 如果只在一段时间内活动，去掉这些日期（`data.start_date`、`data.end_date`），重新运行 `swant cc` 和 `swant disp`。
- 否则去掉出现噪声源的频率（`inv.band_hz`）。

:::{note}
台阵内的噪声源，能量占到约 10 % 以上时通常可以找到；台阵外侧的较难找到。强散射体看起来也会像噪声源。测线无法区分两侧，不能使用这个命令。
:::

## 谱线

机器和电子设备会产生固定频率的干扰。`swant cc` 自动检测这样的谱线，写入 `log.txt` 和 `data/spectral_lines.csv`。如果它们干扰了互相关函数（各个时延上都出现条纹），把列表复制到配置文件中，重新运行这一步：

```yaml
cc:
  notch_hz: [[1.0, 0.02]]       # 每条谱线的 [频率, 半宽]，Hz
```

## 导出 SAC 文件

需要用其他程序处理互相关函数时使用。

```bash
swant export-sac -c my.yaml -o sac              # 叠加结果
swant export-sac -c my.yaml -o sac_days --daily # 每个子叠加（cc.substack_hours）
```

`--stations` 只导出所列台站之间的台对。在 Python 中可以用 [`swant.api`](../api.zh.md) 直接读取互相关函数。
