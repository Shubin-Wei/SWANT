# 频散

中文 | [English](dispersion.md)

## 参考曲线

参考曲线用来确定两个台站之间相隔多少周。`swant disp` 从台阵的频率–贝塞尔（F-J）谱上提取它。请在 `output/3_disp/figures/fj_reference.png` 中检查，这张图在逐对测量之前就会画出：曲线应当沿着基阶面波，通常是最低的一条连续能量脊。如果不是，中止命令并修正曲线。

![台阵谱和参考曲线](../figures/dense/fj_reference.svg)

*100 个台站的 F-J 谱和参考曲线（黑线）。虚线：能测量的最大波长。*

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

*合成记录，噪声主要来自 240°。左：噪声能量随方位的分布，真实值和估计值。右：2–3 个波长的路径上，改正前后的相速度误差。*

本例中，相速度误差在改正前为 −1.05 % 到 +0.57 %，改正后为 −0.67 % 到 +0.16 %。路径长于约 4.5 个波长时，基本不需要改正。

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

## 相速度图与群速度图

`swant maps` 用每个周期的走时反演该周期的速度图。可以在反演深度之前用来检查测量，也可以作为其他程序的输入。

```bash
swant maps -c my.yaml           # 在 swant disp 之后
```

![几个周期的相速度图](../figures/features/velocity_maps.svg)

*[密集台阵](../tutorials/dense.zh.md)几个周期的相速度。*

相邻周期的图应当相似。如果某个周期与前后明显不同，说明它的测量有问题。

`output/5_maps/data/` 中有速度图、分辨长度和随机误差（`sigma_kms`）。误差由走时的离散程度得到，不包括平滑的影响。对于测线，画出的是速度随沿线距离和周期的变化。

:::{note}
速度很低的盆地内，穿过的路径很少，因为最快的路径会绕开它，所以得到的速度偏高。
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
