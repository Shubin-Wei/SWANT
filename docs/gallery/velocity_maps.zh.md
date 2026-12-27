# 各周期的速度图

中文 | [English](velocity_maps.md)

`swant maps` 把同一周期全部台对的走时反演成一张相速度图或群速度图。它展示的是测量本身，还没有换算到深度。在教程的流程里，它接在[测频散](../tutorial/dispersion.zh.md)之后。

![五个频率的相速度图](../figures/gallery/velocity_maps.svg)

*五个频率的相速度，对应周期 0.5–2 s，36 个台站，范围 11 × 11 km。周期越长，反映的深度越大：西北部的高速体从 1 s 开始出现。相邻周期的图应当相似；某个周期与两边明显不同，说明它的测量有问题。*

## 命令

```bash
swant maps -c my.yaml                  # 在 swant disp 之后
swant maps -c my.yaml --weight 0.3     # 换一个平滑权重；会覆盖前一次的图
```

周期取 `inv.band_hz` 以内的，网格是 `inv.grid_km`，平滑权重是 `inv.weight`。结果在 `output/5_maps/`。用 Python 读取：

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # 或 "group"
values["v_kms"][:, :, 0]                                      # [经度, 纬度]，最短的周期
```

这个例子接着[两分钟的例子](../installation.zh.md#两分钟的例子)做（40 秒）：

```bash
bash examples/methods/maps/run.sh ../swant_quick 8
```

## 说明

- `phase_resolution`、`group_resolution` 两张图给出每个值是多宽范围内的平均，只有比它宽、也比约一个波长宽的构造可以解释。
- 速度很低的盆地里射线很少，因为初至波会绕开它。那里分辨率低，速度也会偏高。
- 对测线，图上画的是速度随测线位置和频率的变化。

[与真实速度图的对比](../validation/synthetic.zh.md#速度图) · [手册](../manual/6_inversion.zh.md) · [参数](../parameters.zh.md#inv第-4-步)
