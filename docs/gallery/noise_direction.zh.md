# 噪声不均匀

中文 | [English](noise_direction.md)

噪声主要来自一侧时，测得的速度会随路径方位变化。设 `disp.direction_correction` 后，SWANT 估计能量来自哪些方向，并改正相速度。适用于瑞雷波和面状台阵。

![噪声能量随方位的分布，以及改正前后的速度误差](../figures/gallery/noise_direction.svg)

*左：噪声能量随来向的分布，真实值和估计值。右：2–3 个波长的路径上，相速度误差随路径方位的变化，改正前和改正后。*

## 命令

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml                  # 重新测量，用时是不改正时的两到五倍
swant inv  -c my.yaml
```

[噪声方向图](../tutorial/correlate.zh.md#噪声的方向)上能量几乎都集中在一两个方向时使用。改正量在 `measurements.h5` 的 `direction_bias` 里。

示例的地下是水平层状介质，噪声主要来自 240°（8 核 1.5 分钟）：

```bash
bash examples/methods/noise_direction/run.sh ../swant_direction 8
```

| 2–3 个波长的路径，误差中位数 | 最低 | 最高 |
|---|---|---|
| 不改正 | −1.05 % | +0.57 % |
| 改正 | −0.67 % | +0.16 % |

## 说明

- 长路径几乎不需要改正：4.5–7 个波长时，改正与否误差都约为 0.2 %。
- 它假定噪声来自远处。台阵内或旁边的噪声源用 [`swant sources`](noise_sources.zh.md)。
- 每个频率至少需要 90 个被接受的台对。群速度不改正。
- 不能用于测线、Love 波和只有单侧的互相关，也不能与 `disp.higher_mode_model` 同用。

[手册](../manual/5_dispersion.zh.md) · [参数](../parameters.zh.md#disp第-3-步)
