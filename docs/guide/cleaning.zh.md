# 2. 预处理

中文 | [English](cleaning.md)

`swant clean` 把各台记录对齐到同一时间网格，去除仪器响应，必要时降低采样率。

```bash
swant clean -c yellowstone.yaml
```

每一步的结果写入各自的文件夹，这一步是 `output/1_clean/`，图件在 `figures/`，日志是 `log.txt`。

## 检查记录

![三个台站的频谱随时间的变化](../figures/regional/spectrogram.svg)

*三个台站地面速度的功率谱密度随时间的变化。*

5–20 s 之间的强能量带是海浪产生的地脉动，也是后面各步使用的信号。细的竖条是地震，空白处没有记录。

:::{tip}
如果某个台站的频谱与其他台站明显不同，用 `data.exclude_stations` 去掉它。各台的噪声水平见 `data/station_noise.csv`。
:::

## 水平分量的方位

测量 [Love 波](radial_anisotropy.zh.md#love-波)之前使用 `swant orient`：仪器方位偏转时，瑞雷波会混入 Love 波。这个命令比较相邻台站的水平分量记录，找出方位偏转、分量接反或有故障的仪器。

```bash
swant orient -c love.yaml       # 在 swant clean -c love.yaml 之后
```

![地图上各台北向分量的方向](../figures/anisotropy/orientation.svg)

*各台北向分量所指的方向，相对于多数台站。红色：偏转 10° 以上。*

西侧孤立的台站相邻台少，它的偏差在误差范围内。这个台网没有需要核对的台站。

`output_love/5_orientation/data/orientation.csv` 列出每个台站的偏差（`turn_deg`，顺时针为正）和误差，并在 `check` 一列注明需要核对的情况：`turned`（偏转）、`turned like its neighbours`（与相邻台一起偏转）、`reversed`（接反）、`one channel weak or dead`（一个分量很弱或没有信号）、`too few stations near`（附近台站太少）。

出现偏差时：

1. 先与野外记录核对；如果记录到地震，再与 P 波的偏振方向核对，以 P 波为准。
2. 偏差得到证实后，用 [StationXML 文件](../files.zh.md#只有方位角没有响应)给出正确的方位，重新运行 `swant clean`。
3. 只偏 10–15° 的台站应当核对，但不要仅凭这一结果修正。

:::{note}
结果是相对的。所有台站共同的偏差（例如漏改磁偏角）看不出来。相邻台站比较的方法依据 Grigoli 等（2012，[doi:10.1111/j.1365-246X.2011.05316.x](https://doi.org/10.1111/j.1365-246X.2011.05316.x)），10° 的界限是 SWANT 的约定。
:::
