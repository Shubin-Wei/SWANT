# 区域台网的公开记录

中文 | [English](regional.md)

这个示例用实测数据，从下载一直做到地壳模型：美国犹他、怀俄明、科罗拉多三州交界的尤因塔山（Uinta Mountains）一带，20 个宽频带台，台距 40–70 km。得到的相速度与已发表的结果比较。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 1 Hz 垂向记录（LHZ），2007 年 12 月和 2008 年 1 月，下载量 0.15 GB | 下载 2 分钟，之后 3.5 分钟 | 0.5 GB | 0.7 GB |

记录来自 USArray 流动台阵（台网代码 TA，[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)），在 EarthScope 数据中心公开。用来比较的相速度是 Ekström（2017，[doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)）的 [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) 分布图，同样用这个台网记录的噪声，但方法不同，台站也多得多。用到它们时请引用。仓库里只有命令和图，没有数据。

## 怎样运行

需要联网：

```bash
bash examples/workflows/regional/run.sh /path/to/regional 8
```

下载只是一条命令，加上 `--list` 就只列出台站和大小：

```bash
swant download -o ta --start 2007-12-01 --end 2008-01-31 \
    --network TA --region -112 -108 39.4 41.6 --channel LHZ
```

有两个设置与 `swant init` 的建议值不同（`examples/workflows/regional/settings.yaml`）：

- `disp.fj_band_hz: [0.024, 0.15]`。这样的台距下，0.15 Hz 以上 F-J 谱没有能量脊。第一遍没有设它，`swant disp` 警告说参考曲线与群速度不符。
- `inv.weight: 0.5`。`swant lcurve` 在 0.05 到 5 之间找不到拐角。用默认的 0.15，模型里会有比台距还小的斑块。

## 应该看到什么

![相速度与已发表分布图的比较](../../examples/workflows/regional/figures/comparison.png)

*(a) 所有台对的相速度、中位数，以及 USANT15 在这一区域的中位数。(b) SWANT 减 USANT15 的差，中位数和离散程度：一种逐台对比较，USANT15 沿路径取平均；一种在 `swant maps` 的图上逐点比较。(c–f) 10 s 和 20 s 的分布图。*

![Vs 模型与棋盘](../../examples/workflows/regional/figures/model.png)

*(a–c) 三个深度的 Vs，相对中位数的百分比。(d–f) 恢复的 100 km 棋盘，线是输入的格子。*

- 两套相速度的中位数，10 到 25 s 相差在 0.5 % 以内，8 s 相差 1.0 %。SWANT 在每个周期都稍慢一点。
- 逐台对的差别，离散程度是 1.1–1.7 %。8–15 s 两者的图构造相同（相关系数 0.79–0.91）；20 和 25 s 差一些（0.7），那里速度本身只变化 1 %。
- 与地质情况相符：尤因塔盆地（北纬 40.3°，西经 110°）和怀俄明南部的盆地慢，夹在中间的尤因塔山东段快。
- 100 km 的格子，10 km 以浅 r 为 0.96，40 km 处为 0.76；幅度恢复的比例从 0.8 降到 0.4。

## 哪些不能信

- 小于约 100 km 的构造，以及台站范围以外的一切。
- 约 20 km 以下的幅度，恢复不到 0.7；还有莫霍面的深度，因为这些周期的相速度定不出一个突变的界面。
- 不能把相符当作独立的证明。两者用同一个台网记录的噪声，可能有同样的偏差。平滑权重是在看过比较之后定的；逐台对的相速度与它无关。

**相关页面**：[从公开数据中心下载记录](../howto/download.zh.md) · [教程](../tutorial.zh.md) · [画相速度和群速度分布图](../howto/velocity_maps.zh.md)
