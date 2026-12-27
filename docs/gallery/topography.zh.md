# 地形

中文 | [English](topography.md)

地形陡峭时，沿地面的路径比地图上的距离长，用地图距离算出的速度偏低。给出高程网格后，SWANT 沿地面计算距离和射线。

![陡峭地面上的一条路径，以及速度偏差随坡度的变化](../figures/gallery/topography.svg)

*左：陡峭地面上的一条路径和它在地图上的长度。右：不改正时速度偏低多少，横轴是地面坡度的均方根。*

## 命令

```bash
gmt grdcut @earth_relief_01s -R105/105.4/34.8/35.2 -Gelevation.nc
```

```yaml
data:
  topography: elevation.nc
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

网格要包含所有台站，并且向外多出两个最大波长。网格间距取最短波长的十分之一左右就够，更密只会更慢（2000 × 1500 个点要几分钟）。

## 说明

- 台阵大部分地方坡度超过约 0.1（6°）时才有影响。
- `dispersion.csv` 给出每个值的地面长度与地图长度之比（`stretch_c`、`stretch_u`）。
- 波只跟随长度大于约三个波长的起伏。`log.txt` 列出低于哪个频率改正不可靠，可用 `inv.band_hz` 去掉。
- 模型的深度从平滑后的地面算起，不是从海平面算起。
- 不能与 `inv.travel_times: waves` 或 `disp.higher_mode_model` 同用。

[手册](../manual/5_dispersion.zh.md) · [参数](../parameters.zh.md#data)
