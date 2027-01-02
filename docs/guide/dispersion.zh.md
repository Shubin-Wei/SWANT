# 4. 频散测量

中文 | [English](dispersion.md)

`swant disp` 测量每个台对的相速度和群速度随周期的变化。

```bash
swant disp -c yellowstone.yaml
```

这一步接受了 4018 个台对的 9.5 万个相速度，写入 `output/3_disp/data/dispersion.csv`。配置文件中把频带限制在 6.7–50 s：周期更短时，其他波与直达面波一样强；周期更长时，足够长的台对很少。

## 参考曲线

相位每过一周就会重复。参考曲线取自整个台阵的频率–贝塞尔（F-J）谱，用来确定两台之间相隔多少周。

![台阵谱和参考曲线](../figures/regional/fj_reference.svg)

*台阵的 F-J 谱和参考曲线（黑线）。频带的中点低于 1 Hz 时，横轴为周期；高于 1 Hz 时，横轴为频率，曲线的走向随之相反。*

先检查这张图（`output/3_disp/figures/fj_reference.png`），它在逐对测量之前就会画出。曲线应当沿着基阶面波，通常是最低的一条连续能量脊。如果不是，中止命令并修正曲线。

**曲线在频带一端离开能量脊。** 限制拾取的频带：

```yaml
disp:
  fj_band_hz: [0.4, 2.0]                # Hz
```

**曲线落在错误的能量脊上。** 在正确的能量脊附近给出一个或几个点：

```yaml
disp:
  fj_points: [[0.5, 2.4], [1.0, 1.6]]   # [Hz, km/s]
```

**能量脊在顶部或底部被截断。** 放宽 `data.velocity_range_kms`。

**没有清楚的能量脊。** 使用其他来源的一维 Vs 模型，或相速度曲线（`reference: file`）：

```yaml
disp:
  reference: model
  reference_file: reference_model.csv   # 两列 depth_km, vs_kms
```

然后重新运行 `swant disp`。文件格式见[输入文件](../files.zh.md#swant-disp-的参考文件)。

:::{note}
参考曲线允许有 10 % 以内的误差（`disp.reference_error`）。误差更大时，`log.txt` 中会有这些迹象：许多值因 `cycle ambiguous`（整周数不确定）被拒绝；与群速度不一致；两台之间的走时与经过中间台站的两段走时之和不一致。没有这些提示，并不能证明参考曲线正确。
:::

## 检查频散曲线

![一个台对的测量](../figures/regional/pair.svg)

*上：一个台对的互相关函数。左：群速度。右：相速度，是若干条相差整周的平行分支之一。*

![所有台对的频散曲线](../figures/regional/dispersion.svg)

*所有台对的群速度（左）和相速度（右）（灰），中位数和一倍标准差（黑）。红线为参考曲线。*

相速度应当在参考曲线附近集中成一束。如果出现与之平行的第二束，说明整周数有误。

:::{note}
`log.txt` 末尾按[原因](../files.zh.md#值被剔除的原因)列出被拒绝的数量。大部分是因为台间距不足两个波长。
:::

## 分区参考

台阵一部分在基岩上、一部分在厚沉积上时，使用局部的参考曲线。

**测线**默认就是这样：每个台对使用所在一段的参考曲线，可在 `fj_reference_local.png` 中检查。

**面阵**需要设置滑动子台阵的直径，以波长为单位：

```yaml
disp:
  fj_areal_window_wavelengths: 4
```

这时 `fj_local_maps.png` 画出各处的参考速度。基阶是最强的能量脊时，这个设置有帮助；如果高阶面波同样强，局部曲线可能会跟到高阶上。

也可以用三维 Vs 模型作参考：设 `reference: model`，在 `disp.reference_file` 中给出含 `lon,lat,depth_km,vs_kms` 四列的表，例如以前反演得到的 `vs_model.csv`。

## 单侧噪声

噪声主要来自一侧时，测得的相速度会随路径方位变化。这项改正由互相关函数估计噪声的分布，并去除它的影响。

```yaml
disp:
  direction_correction: true
```

![噪声能量随方位的分布，以及改正前后的速度误差](../figures/features/noise_direction.svg)

*合成记录，噪声主要来自 240°。左：噪声能量随方位的分布，颜色为真实值，黑线为估计值。右：2–3 个波长的路径上，改正前（Before）和改正后（After）相速度误差的中位数。*

本例中，误差的中位数随方位在改正前为 −1.2 % 到 +0.6 %，改正后为 −0.7 % 到 +0.2 %。路径长于约 4.5 个波长时，基本不需要改正。

:::{note}
这项改正用于面阵的瑞雷波，并假定噪声来自远处；台阵附近的噪声源见 [`swant sources`](correlation.zh.md#台阵附近的噪声源)。它不能与第一高阶改正同时使用。
:::

## 第一高阶

第一高阶与基阶同时到达时（例如在软沉积上），测得的相速度可能偏差 1–3 %。SWANT 不会自动发现这种情况。

检查的办法是把第一次反演的模型交给程序，重新测量：

```bash
cp output/4_inv/data/vs_model.csv first_model.csv
```

```yaml
disp:
  higher_mode_model: first_model.csv
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

![第一高阶较强的 F-J 谱](../figures/features/higher_mode.svg)

*合成模型上 100 个台站的 F-J 谱。基阶上方是第一高阶的能量脊。*

`output/3_disp/log.txt` 列出发现高阶的频率，只对这些频率作改正。请比较改正前后的速度，特别是最低频率附近。

:::{note}
改正的结果取决于第一次得到的模型。如果参考曲线本身就在高阶上，这项改正没有用。它只用于瑞雷波，不能与 `data.topography` 同时使用。
:::

## 地形

在陡峭的地面上，沿地表的路径比地图上的距离长，得到的速度偏低。给出高程网格后，SWANT 沿地表计算距离。台阵大部分地方的坡度超过约 0.1（6°）时使用。

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

然后重新运行 `swant disp` 和 `swant inv`。网格应当包含所有台站，并向外延伸约两个最大波长。

:::{note}
面波沿着比约三个波长更长的起伏传播。`log.txt` 写明在哪些频率以下改正不可靠。这时模型的深度从平滑后的地面算起。
:::
