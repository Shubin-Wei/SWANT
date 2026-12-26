# 画相速度和群速度分布图

中文 | [English](velocity_maps.md)

`swant maps` 对每个周期，用全部台对的走时反演一张相速度或群速度分布图。这一步不涉及深度，图上是测量本身的结果，还没有经过 Vs 模型。

![三个周期真实的和恢复的相速度图，以及它们的分辨率](../../examples/methods/maps/figures/maps.png)

*合成台阵。左：真实相速度；中：得到的分布图；右：分辨率。*

## 什么时候用

- 反演深度之前先看看测量结果。
- 弄清三维模型里的一个构造来自数据，还是来自求深度的那一步。
- 与已发表的速度图比较，或供别的程序使用。

## 怎么跑

只需要跑完 `swant disp`，瑞雷波、Love 波都可以：

```bash
swant maps -c my.yaml
swant maps -c my.yaml --weight 0.3      # 换一个平滑权重
```

参数用三维反演的（`inv.band_hz`、`inv.grid_km`、`inv.weight` 等），所以分布图与模型的节点相同。相速度和群速度都会画。

在 Python 里：

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # 或 "group"
values["v_kms"][:, :, 0]  # [经度, 纬度]：最短周期的图
```

## 看结果

`5_maps/figures` 里：

- `phase_velocity.png`、`group_velocity.png` 是速度图。相邻周期的图应当相似，变化是渐变的。
- `phase_resolution.png`、`group_resolution.png` 是各处的分辨率，只解释比它宽的构造。
- `phase_profile.png`、`group_profile.png` 是测线用的，代替上面的图：速度随沿线距离和频率的变化。
- `fit.png` 是各周期的残差和走时个数。

`5_maps/data/maps.csv` 是每个周期、每个节点的值。

速度图合理而三维模型不合理时，检查起始模型、Vp/Vs 和深度节点。速度图本身不合理时，回去检查测量。

## 注意

- 换两三个权重比较，只解释不变的部分。适合三维模型的权重，对最长几个周期可能太强。
- 很慢的盆地里射线很少，因为首到波会绕过去。那里的分辨率图是暗的，速度偏快。
- 最长的几个周期够长的台对少，一个值是台阵很大一部分的平均。
- 台站以外和测线两旁的值来自平滑。

## 相关页面

- 示例：[相速度分布图](../examples/maps.zh.md)、[区域台网的公开记录](../examples/regional.zh.md)
- 方法：[方法第 6c 节](../methods/6c_period_maps.zh.md)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
