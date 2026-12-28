# 台站时钟误差

中文 | [English](clocks.md)

某个台站的时钟偏了 τ 秒，它与其他台的所有互相关都会整体平移：正时延一侧（能量从台 1 传向台 2）晚 τ，负时延一侧早 τ。**正的 `offset_s` 表示时间戳偏早（钟走慢），把时间戳加上 `offset_s` 即可改正。** `swant clock` 在 `swant cc` 之后按全阵中位数检查各台的相对时钟误差，**只检查，不改数据**。

![各台站随时间窗口变化的时钟误差](../figures/gallery/clocks.svg)

*36 台 30 天的合成台阵：分别加入一个固定偏差、一个线性漂移和一个中途跳变。上图为各时间窗口的色块图，按最大绝对偏差排序；下图为时间序列（灰色为正常台，彩色为标记台），虚线为互相关最高频率的四分之一周期。*

## 命令

```bash
swant clock -c my.yaml                  # 在 swant cc 之后运行
```

结果写在 `output/5_clock/data/`：

- `clocks.csv`：每个台站、每个时间窗口一行（`offset_s`、`error_s`、时间变化 `var_s`、`var_error_s`、`n_pairs`；正值表示时间戳偏早）。
- `stations.csv`：每个台站一行（`mean_offset_s`、`mean_error_s`、`max_abs_offset_s`、`drift_range_s`、日期、`check`）。
- `bands.csv`：所用频带、窗口天数、双侧信噪比通过比例、残差均方根、四分之一周期、波束方向对比度 `beam_db` 和可测上限 `max_offset_s`。

| `check` | 含义 |
|---|---|
| `offset` | 固定偏差同时超过 3σ 和四分之一周期 `1 / (4 fmax)` |
| `drift/jump` | 不同窗口之间的峰峰值变化同时超过 3σ 和四分之一周期 `1 / (4 fmax)` |
| `uneven noise` | 噪声方向对比度 ≥ 6 dB；不报固定偏差（留 `NaN`），只检查时间变化 `drift/jump` |
| `unmeasurable` | 固定偏差超出可测上限 `max_offset_s`，或细频带台站中位对称残差超过半个周期 |

## 方法

有每日互相关文件（`2_cc/data/days/*.h5`）时，分三步：

1. **相对迭代对齐参考互相关（RCF）的时间平移**（Hable 等 2018，3.2–3.3 与 4.3 节，图 9–10）：从记录数最多的窗口起步，用向量化 FFT 波形互相关（信噪比 ≥ 1.0、`CC >= 0.85 * CC_av`、`CC²` 加权配 Huber IRLS）对齐并重新叠加，最多迭代 3 次。平稳的噪声方向不均匀对窗口和 RCF 的影响相同，因此会自动抵消。
2. **噪声方向性检查**（`swant.beam.bands_power`；Ruigrok 等 2017）：检查面波慢度环上的波束峰值与中位数之比（线阵用正负支振幅比中位数）。对比度 ≥ 6 dB（4 倍功率）时不报固定偏差（记为 `uneven noise`）。
3. **对齐叠加后的正负时延对称性**（Weemstra 等 2021，5–7 节；Naranjo 等 2024，OCloC，2.2–2.6 节）：用台间距 ≥ 1.5 波长且双侧信噪比 ≥ 5 的台对，先在粗频带上于 `[-delta_max, +delta_max]`（`delta_max = min(0.85 * maxlag - dist_km / v_slow, 3 * T_coarse)`）内做相干加权波形对称性粗搜并用 Huber IRLS（`k = 1.345`；Huber 1964）反演，再由低频到高频迭代做精细波形对称性反演。

没有每日文件时（例如读入外部互相关），只对 `stack.h5` 做第 2–3 步，`clocks.csv` 仅含一个窗口（`all`）。单边互相关没有正负对称性，程序会直接报错。

## 说明

- 全阵一起平移看不出来，所有结果都是相对于全阵中位数的。
- 正负号约定：正的 `offset_s` 表示台站时间戳偏早（钟走慢），时间戳加 `offset_s` 即可改正。
- 最短可分辨持续时间：`window_days`（写在 `bands.csv` 和日志中）；短于一个窗口的误差会被窗口叠加平均掉。
- 可测上限：`max_offset_s = median(min(0.85 * maxlag - dist_km / v_slow, 3 * T_coarse))`，超出后无法可靠测定，记为 `NaN`（`unmeasurable`）。
- 两侧等强时，对称叠加把原波形乘以 `cos(2πfτ)`：小于四分之一周期 `1 / (4f)` 只变弱，超过则反号；两侧不等强时，更小的平移就会直接带来相速度偏差。
- 瑞雷波（`ZZ`）和 Love 波（`TT`）的双边互相关均可使用。

[水平通道的方位角](azimuths.zh.md) · [命令](../commands.zh.md)
