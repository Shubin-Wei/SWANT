# 3. 互相关

中文 | [English](correlation.md)

`swant cc` 对每个台对的噪声做互相关，并把所有日期叠加。互相关函数中包含在两台之间传播的面波。

```bash
swant cc -c yellowstone.yaml
```

## 检查互相关函数

![互相关函数随台间距的变化](../figures/regional/ccf_waveforms.svg)

*按台间距排列的互相关函数。底色：速度为 2.5–4.5 km/s（`data.velocity_range_kms`）时的到时范围。*

![互相关函数随台间距变化的彩色图](../figures/regional/ccf_image.svg)

*同样的互相关函数，按台间距分段平均。*

面波呈 V 形：台间距越大，到时越晚，正、负时延上都有。它应当落在底色范围内。

:::{warning}
如果看不到 V 形，不要继续往下做，应当增加记录天数或更换频带。
:::

## 噪声方向

![噪声能量随方向和慢度的分布](../figures/regional/noise_direction.svg)

*噪声能量随来向和慢度（速度的倒数）的分布。*

面波在各个方向上的速度相近，所以呈环形。本例 10–50 s 的环足够完整，可以测量。处理其他数据时，还可能看到：

- **一小段圆弧**：噪声几乎都来自一侧，应当对相速度作改正（[单侧噪声](dispersion.zh.md#单侧噪声)）。
- **靠近中心的亮点**：近于垂直入射的体波，或各台共有的信号。测量时应避开这个频带。
- **没有圆环**，如本例的 5 s 以下：台间距对这样短的波来说太大，或者其中没有面波。

只有面阵才画这张图，测线无法求出噪声的来向。

## 有问题的日期

![一个台对的互相关函数随日期的变化](../figures/regional/ccf_time.svg)

*一个台对的互相关函数，九天滑动平均，顶部为全部叠加的结果。虚线：预期的到时范围。*

到时应当像本例的三个月一样保持不变。如果出现跳变，说明[台站时钟](#台站时钟)可能有误。

`swant cc` 还把每个台站每一天的互相关函数与其余各天的叠加结果比较。`output/2_cc/data/station_days.csv` 给出相似度（1 为完全相同），`log.txt` 列出最低的几个。程序不会自动去掉任何数据。查看这些台站和日期的记录，需要时用 `data.exclude_stations` 去掉台站，或缩短时间范围（`data.start_date`、`data.end_date`），再运行 `swant cc`。

:::{note}
当天噪声较弱时，相似度也会偏低。每天都存在的错误，例如极性接反，看不出来。
:::

## 台站时钟

怀疑某些台站的时钟有误时使用 `swant clock`，例如 GPS 曾经失锁。时钟误差使整条互相关函数平移，正、负时延上的面波移向同一侧。

```bash
swant clock -c my.yaml          # 在 swant cc 之后
```

![三个台对每天的互相关函数，每对各有一台时钟有误](../figures/features/clocks.svg)

*36 个台站 30 天的合成记录：三个台对每天的互相关函数。从左到右，台对中分别有一台的时钟漂移、跳变和存在固定偏差。虚线：时钟正确时的到时。*

`output/5_clock/data/stations.csv` 给出每个台站的偏差和变化范围，并在 `check` 中注明：`offset`（固定偏差）、`drift/jump`（漂移或跳变）、`uneven noise`（噪声不均匀）或 `unmeasurable`（无法测量）。`offset_s` 为正表示时间标记偏早。这个命令不改动数据：需要自行修正记录，或去掉这些台站或日期。

:::{note}
偏差是相对于全台阵中位数的。如果噪声主要来自一侧，到时也会移动，这时只报告随时间的变化，固定偏差留空。
:::

## 台阵附近的噪声源

互相关函数中，V 形两支之间出现其他到时，说明台阵附近可能有工厂、道路或瀑布等噪声源，这时使用 `swant sources`。它给出噪声源的位置，并列出受影响的台对。

```bash
swant sources -c my.yaml        # 在 swant disp 之后；用于面阵的瑞雷波
```

![台阵内一个噪声源的位置](../figures/features/noise_sources.svg)

*合成台阵内一个噪声源的位置。颜色表示假定噪声源在该点时对互相关函数的解释程度，最佳位置为 1。星号：找到的噪声源，与真实位置相距 0.27 km；周围的圈：解释程度不低于一半的范围。波长为 3.5 km。*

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
