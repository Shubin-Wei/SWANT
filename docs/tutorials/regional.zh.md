# 区域台网

中文 | [English](regional.md)

本教程用 USArray 流动台阵的公开记录（台网 TA，[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)）对黄石地区的地壳成像：92 个台站，间距约 60 km，三个月，每秒一个采样点。内容涵盖 SWANT 的全部步骤，从下载数据到检验模型。

全程约需 10 GB 磁盘空间。用 14 个核，除下载外，得到模型约需 15 分钟。

## 下载

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ
```

下载后，文件夹 `ta` 中有连续记录（1 GB）、仪器响应和台站表。加 `--list` 只列出台站和数据量，不下载。

:::{tip}
下载中断时，重复同一条命令即可，只下载缺少的部分。
:::

## 配置文件

`swant init` 读取记录和台站表，写出配置文件，并给每个参数填上建议值。

```bash
swant init -o yellowstone.yaml --raw ta/waveforms --stations ta/stations.csv \
    --response ta/responses --out output
```

在 `yellowstone.yaml` 中修改下面几项，原因见后面各节：

```yaml
disp:
  fmin_hz: 0.02       # 50 s
  fmax_hz: 0.15       # 6.7 s
inv:
  weight: 0.5
plots:
  section_lines: [[-114.7, 42.56, -108.27, 45.56], [-112.55, 46.47, -108.85, 42.39]]
```

`plots.section_lines` 给出每条垂直剖面两端的经纬度。这里一条沿蛇河平原，一条与之垂直，都经过黄石。

![地形图上的台站](../figures/regional/stations.svg)

*92 个台站，最长台间距 930 km。*

## 预处理

`swant clean` 把各台记录对齐到同一时间网格，去除仪器响应，必要时降低采样率。

```bash
swant clean -c yellowstone.yaml
```

每一步的结果写入各自的文件夹，这一步是 `output/1_clean/`，图件在 `figures/`，日志是 `log.txt`。

![三个台站的频谱随时间的变化](../figures/regional/spectrogram.svg)

*三个台站地面速度的功率谱密度随时间的变化。*

5–20 s 之间的强能量带是海浪产生的地脉动，也是后面各步使用的信号。细的竖条是地震，空白处没有记录。

:::{tip}
如果某个台站的频谱与其他台站明显不同，用 `data.exclude_stations` 去掉它。各台的噪声水平见 `data/station_noise.csv`。
:::

## 互相关

`swant cc` 对每个台对的噪声做互相关，并把所有日期叠加。互相关函数中包含在两台之间传播的面波。

```bash
swant cc -c yellowstone.yaml
```

![互相关函数随台间距的变化](../figures/regional/ccf_waveforms.svg)

*按台间距排列的互相关函数。底色：速度为 2.5–4.5 km/s（`data.velocity_range_kms`）时的到时范围。*

![互相关函数随台间距变化的彩色图](../figures/regional/ccf_image.svg)

*同样的互相关函数，按台间距分段平均。*

面波呈 V 形：台间距越大，到时越晚，正、负时延上都有。它应当落在底色范围内。

:::{warning}
如果看不到 V 形，不要继续往下做，应当增加记录天数或更换频带。
:::

![噪声能量随方向和慢度的分布](../figures/regional/noise_direction.svg)

*噪声能量随来向和慢度（速度的倒数）的分布。*

面波在各个方向上的速度相近，所以呈环形。10–50 s 的环足够完整，可以测量。5 s 以下没有环，因为台间距对这样短的波来说太大。

![一个台对的互相关函数随日期的变化](../figures/regional/ccf_time.svg)

*一个台对的互相关函数，九天滑动平均，顶部为全部叠加的结果。虚线：预期的到时范围。*

三个月内到时保持不变。如果出现跳变，说明台站时钟可能有误（[`swant clock`](../features/data.zh.md#台站时钟)）。

## 频散测量

`swant disp` 测量每个台对的相速度和群速度随周期的变化。前面把频带限制在 6.7–50 s：周期更短时，其他波与直达面波一样强；周期更长时，足够长的台对很少。

```bash
swant disp -c yellowstone.yaml
```

这一步接受了 4018 个台对的 9.5 万个相速度，写入 `output/3_disp/data/dispersion.csv`。

![台阵谱和参考曲线](../figures/regional/fj_reference.svg)

*台阵的频率–贝塞尔（F-J）谱和参考曲线（黑线）。频带的中点低于 1 Hz 时，横轴为周期；高于 1 Hz 时，横轴为频率，曲线的走向随之相反。*

相位每过一周就会重复。参考曲线取自整个台阵的谱，用来确定两台之间相隔多少周。它应当沿着基阶面波，通常是最低的一条连续能量脊。如果没有，见[参考曲线](../features/dispersion.zh.md#参考曲线)。

![一个台对的测量](../figures/regional/pair.svg)

*上：一个台对的互相关函数。左：群速度。右：相速度，是若干条相差整周的平行分支之一。*

![所有台对的频散曲线](../figures/regional/dispersion.svg)

*所有台对的群速度（左）和相速度（右），参考曲线（红），中位数和一倍标准差（黑）。*

相速度应当在参考曲线附近集中成一束。如果出现与之平行的第二束，说明整周数有误。

:::{note}
`log.txt` 末尾按[原因](../files.zh.md#值被剔除的原因)列出被拒绝的数量。大部分是因为台间距不足两个波长。
:::

## 反演

`swant inv` 把所有台对、所有周期的相位走时一起反演，得到三维网格上的横波速度（Vs）。

```bash
swant inv -c yellowstone.yaml
```

这里用了 7 个周期的 19641 个走时。网格、深度和起始模型由数据推出。`inv.weight` 控制模型的平滑程度：用默认值 0.15 时，模型中出现比台间距还窄的斑块，所以前面设为 0.5（[如何选取](../features/tests.zh.md#平滑权重)）。模型在 `output/4_inv/data/vs_model.csv` 和 `vs_model.nc` 中。

![起始模型和最终模型](../figures/regional/vs_model_1d.svg)

*起始模型（虚线）、各处的最终模型（彩色）和它们的中位数（黑）。*

![反演前后的走时残差](../figures/regional/residuals.svg)

*起始模型和最终模型的走时残差。*

残差应当以零为中心，并且变小。这里标准差由 2.3 s 降到 1.1 s，约为走时的 1 %。`log.txt` 的小结中应当写明 `converged`（已收敛）。

![六个深度的 Vs](../figures/regional/slices.svg)

*六个深度的 Vs，每张图各有色标。*

地表东南部的低速区是怀俄明州的沉积盆地。44.4° N、110.5° W 处的低速区在 10–15 km 最明显，位于黄石破火山口下方。30 km 以下，低速区向西南延伸到蛇河平原下方。

![Vs 垂直剖面](../figures/regional/sections.svg)

*沿两条剖面的 Vs。*

![Vs 相对变化的垂直剖面](../figures/regional/sections_change.svg)

*同样两条剖面，相对各深度平均 Vs 的变化。*

:::{note}
最短的波长为 20 km，所以约 7–10 km 以浅只能得到平均的 Vs。这个深度写在 `log.txt` 中。
:::

![三个周期的射线路径](../figures/regional/paths.svg)

*三个周期的射线路径，每个周期最多画 2000 条。*

![剖面上数据的灵敏度](../figures/regional/coverage.svg)

*走时对两条剖面上 Vs 的灵敏度（导数加权和）。颜色越深，覆盖越好。*

覆盖差的地方，模型取决于起始模型和平滑，而不是数据。

## 分辨率与误差

`swant checker` 检验数据能分辨多大的结构：在同样的路径上计算棋盘模型的走时，加上噪声，再做反演。

```bash
swant checker -c yellowstone.yaml --size 150
```

![格子为 150 km 的棋盘检验](../figures/regional/checker.svg)

*输入的棋盘和六个深度恢复的结果，百分数为恢复的幅度比例。*

150 km 的格子在地表恢复了 91 % 的幅度，在 75 km 深处恢复了 40 %。同样大小的真实结构，在深部也会这样减弱。

`swant resolution` 计算模型在多大范围内取平均，加 `--errors` 还给出 Vs 的标准差。

```bash
swant resolution -c yellowstone.yaml --errors
```

![六个深度的分辨长度](../figures/regional/resolution_length.svg)

*水平分辨长度。*

![六个深度的 Vs 标准差](../figures/regional/errors.svg)

*Vs 的标准差。*

分辨长度由地表的 43 km 增大到 75 km 深处的 71 km。此外，面波也分辨不了比一个波长更窄的结构，50 s 的波长为 190 km。大部分地方的标准差约为 1 %。

:::{important}
只解释同时满足这两个条件的异常：宽度大于分辨长度，也大于波长；幅度至少是标准差的两倍。
:::

## 下一步

- [各向异性](anisotropy.zh.md)：用同一批台站继续做 Love 波、径向和方位各向异性。
- [验证](../validation.zh.md)：把相速度与已发表的模型对比。
- [方法](../manual/index.zh.md)：各步的原理。
