# 在陡峭地形上使用

中文 | [English](topography.md)

地面陡峭时，沿地表的路径比平面距离长，按平面距离算出的速度偏低。在 `data.topography` 中给出高程网格后，`swant disp`、`swant inv` 和 `swant maps` 都沿地表计算距离和射线。

**用在哪一步：** `swant disp` 之前设好，反演和速度分布图都随之采用；两种波都适用。

## 什么时候用

台阵的相当一部分坡度超过约 0.1（6°）时。均方根坡度为 0.3 时，不改正的速度约偏低 2 %。

## 怎么跑

用 GMT 生成 NetCDF 网格。它必须包含所有台站，并宜在台站外多留出两个最长波长：

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

然后从 `swant disp` 起重跑。

## 看结果

- `dispersion.csv` 的 `stretch_c`、`stretch_u` 是沿地表的长度与平面长度之比。都接近 1 时，地形对这个台阵没有影响。
- `3_disp/log.txt` 写明低于哪个频率改正不可靠，并给出误差的上限。在意这项误差时，用 `inv.band_hz` 去掉这些频率。

## 注意

- 波只跟随比波长长得多的起伏。大部分起伏长于约三个波长时改正可靠；更短的起伏会使波散射，程序不计算这一部分。
- 模型的深度从平滑后的地面起算，不是从海平面起算。
- 不能与 `inv.travel_times: waves`、`swant checker --waves` 或 `disp.higher_mode_model` 同时使用。

## 相关页面

- 方法：[方法第 5 节](../methods/5_dispersion.zh.md#陡峭地形datatopography)
- 设置：[参数](../parameters.zh.md#data)
