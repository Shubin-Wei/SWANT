# 在陡峭地形上使用

中文 | [English](topography.md)

## 做什么

在 `data.topography` 中给出高程网格后，`swant disp`、`swant inv` 和 `swant maps` 都沿地表计算距离和射线，不再按平面距离。

## 什么时候用，什么时候不用

- 台阵的相当一部分坡度超过约 0.1。这时沿地表的路径比平面距离长，不改正时速度偏低。
- 不能与 `inv.travel_times: waves`、`swant checker --waves` 或 `disp.higher_mode_model` 一起用，它们只适用于平坦地面。

## 怎么跑

高程网格是 GMT 写出的 NetCDF 文件，例如 `gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc`。它必须包含所有台站，并宜在台站外多留出两个最长波长。

```yaml
data:
  topography: elevation.nc
```

然后从 `swant disp` 起重跑。

## 看哪张图，怎样判断

- `dispersion.csv` 的 `stretch_c`、`stretch_u` 两列：沿地表的长度与平面长度之比。都接近 1 时，地形对这个台阵没有影响。
- `3_disp/log.txt`：改正在哪些频率上不可靠。在意这项误差时，用 `inv.band_hz` 去掉这些频率。

## 局限

不设 `data.topography` 时，距离按椭球面计算。地形陡峭时沿地表的路径更长，测得的速度按同一比例偏低：均方根坡度 0.3（17°）的山地上的合成台阵，相速度中位偏低 1.5 %，群速度 2.1 %，二十分之一的路径分别偏低 3.7 % 和 4.9 % 以上。给出高程后，误差与平地上相同（[第 5 节](../methods/5_dispersion.zh.md#陡峭地形datatopography)）。

波只跟随比波长长得多的起伏。较短的起伏使波散射，既可能使它变慢，也可能使它变快，程序不计入这一部分。平滑后仍保留地面额外长度的一半以上时，也就是大部分起伏长于三个波长时，改正可信：在二维弹性波动方程的模拟中，波走过 20 km 的粗糙地面（均方根坡度 0.15–0.3），这时剩余的影响平均为原来的四分之一，最多 40 %。波长更长时，改正与不改正相差无几：相位误差相当于 0.01–0.2 km，最多为路径的 1 %；起伏长度约为两个波长时，相当一部分波被散射到地下，误差可达 0.5 km。剩余的影响与坡度的平方成正比，坡度 0.1 时只有 0.25 时的六分之一。坡度大于 0.3 的情形没有检验。

`swant disp` 把改正开始可信的频率写进 `params.yaml`（`topography_trusted_from_hz`），并对更低的频率给出警告和误差的上限。这一误差不能忽略时，用 `inv.band_hz` 去掉这些频率。要改正它们，须模拟起伏地表上的完整波场。

模型的深度从平滑后的地面起算，不是从海平面起算。

## 相关页面

- 原理和检验：[方法第 5 节](../methods/5_dispersion.zh.md#陡峭地形datatopography)
- 设置：[参数](../parameters.zh.md#data)
- 检验过什么：[检验到什么程度](../tests.zh.md)
