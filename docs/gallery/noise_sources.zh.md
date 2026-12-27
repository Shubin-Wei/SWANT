# 台阵附近的噪声源

中文 | [English](noise_sources.md)

台阵附近的厂矿、道路或瀑布会在直达波之前带来别的到时。`swant sources` 在叠加后的互相关里寻找这类噪声源，给出位置，并列出受影响的路径。它在 `swant disp` 之后运行，适用于瑞雷波和面状台阵。

![各个位置的噪声源能在多大程度上解释互相关](../figures/gallery/noise_sources.svg)

*假设噪声源在各个位置时，能在多大程度上解释互相关，以最好的位置为 0 dB，低于 −6 dB 处不着色。星号：找到的噪声源，离真实位置 0.27 km；波长为 3.5 km。星号周围的线表示位置的不确定范围。*

## 命令

```bash
swant sources -c my.yaml               # 在 swant disp 之后；没有要设的参数
```

结果在 `output/5_sources/data/`：`sources.csv` 是位置，`affected_paths.csv` 是噪声源的波早于直达波的台对。

噪声源只在一段时间里活动时，复制一份配置，换一个 `output_dir`，去掉这段时间，从 `swant cc` 重新做：

```yaml
data:
  start_date: 2024-05-01
  end_date: 2024-05-20
```

示例在[两分钟的例子](../installation.zh.md#两分钟的例子)的记录里加入一个台阵内的噪声源，占记录能量的 20 %（8 核 3 分钟）：

```bash
bash examples/methods/noise_sources/run.sh ../swant_quick ../swant_sources 8
```

## 说明

- 这个噪声源使相速度误差的中位数从 0.59 % 增大到 1.29 %。应去掉受影响的路径，或者改用没有它的时间段。
- 噪声源占台阵内记录能量约 10 % 以上时，一般能找到；在台阵外侧的较难找到。
- 星号处也可能是一个强散射体。
- 远处噪声集中来自一侧的情况，见[噪声不均匀](noise_direction.zh.md)。

[手册](../manual/3_correlation.zh.md)
