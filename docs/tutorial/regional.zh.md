# 区域台网

中文 | [English](regional.md)

台间距几十公里时，用的是几秒到几十秒的面波，反映地壳。本页从下载公开记录一直做到模型：美国犹他、怀俄明、科罗拉多三州交界的尤因塔山（Uinta Mountains）一带，20 个宽频带台，台间距 40–70 km。

## 特别之处

- 1 Hz 的记录就够，但需要几周到几个月。
- 不同台网的仪器不同，要去仪器响应（`--response`）。
- 不给 `--velocity` 时，最长台对超过 100 km，`swant init` 取 2.5–4.5 km/s。
- 只有波长大于台间距左右时，F-J 谱上才有脊，参考曲线的频带通常要加以限制。
- 有已发表的速度图可以比较，所以值得做[速度分布图](velocity_maps.zh.md)。

## 设置

| 设置 | 取值 | 理由 |
|---|---|---|
| `disp.fj_band_hz` | `[0.024, 0.15]` | 这样的台间距，0.15 Hz 以上 F-J 谱没有脊。第一遍没有设它，`swant disp` 警告说参考曲线与群速度不符 |
| `inv.weight` | 0.5 | `swant lcurve` 在 0.05 到 5 之间找不到拐角；用默认的 0.15，模型里有比台间距还小的斑块 |

## 运行示例

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 1 Hz 垂向记录（LHZ），2007 年 12 月和 2008 年 1 月，下载量 0.15 GB | 下载 2 分钟，之后 3.5 分钟 | 0.5 GB | 0.7 GB |

需要联网：

```bash
bash examples/workflows/regional/run.sh ../swant_regional 8
```

下载只是一条命令，加上 `--list` 就只列出台站和大小（[下载记录](download.zh.md)）：

```bash
swant download -o ta --start 2007-12-01 --end 2008-01-31 \
    --network TA --region -112 -108 39.4 41.6 --channel LHZ
```

记录来自 USArray 流动台阵（台网代码 TA，[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)），在 EarthScope 数据中心公开，用到时请引用。仓库里只有命令和图，没有数据。

## 看结果

![Vs 模型与棋盘](../../examples/workflows/regional/figures/model.png)

*(a–c) 三个深度的 Vs，相对中位数的百分比。(d–f) 恢复的 100 km 棋盘，线是输入的格子。*

模型在尤因塔盆地（40.3° N，110° W）和怀俄明南部的盆地为低速，两者之间尤因塔山东段的下方为高速。棋盘到 40 km 深仍能辨认，振幅在地表恢复 0.8，在 40 km 恢复 0.4。台网内 100 km 及以上的构造可以解释。

## 与已发表的速度对比

Ekström（2017，[doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)）的 [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) 分布图同样用这个台网记录的噪声，但方法不同，台站也多得多。

![相速度与已发表分布图的比较](../../examples/workflows/regional/figures/comparison.png)

*(a) 所有台对的相速度、中位数，以及 USANT15 在这一区域的中位数。(b) SWANT 减 USANT15 的差，中位数和离散程度，分为逐台对和逐像元两种比较。*

![USANT15 与 SWANT 的分布图和两者之差](../../examples/workflows/regional/figures/comparison_maps.png)

*USANT15、SWANT 和两者之差：10 s (a–c)，20 s (d–f)。*

逐台对比较，10–25 s 的相速度比已发表结果低 0.3 到 0.4 %（中位数），8 s 低 1.0 %。8–15 s 两套分布图显示的构造相同（相关系数 0.79–0.91）。其他周期见[结果对比](../comparison/published.zh.md#美国西部相速度)。

## 相关页面

- [瑞雷波：三维 Vs](rayleigh.zh.md)、[相速度与群速度分布图](velocity_maps.zh.md)
- [下载记录](download.zh.md)
