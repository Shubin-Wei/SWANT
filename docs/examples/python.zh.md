# 用 Python 画自己的图

中文 | [English](python.md)

SWANT 自带的图是用来检查的，写论文时总要画自己的图。这个示例只用 `swant.api`、NumPy、SciPy 和 Matplotlib，用结果画出四种图，全部写在一个供人复制的脚本里。

| 数据 | 用时（1 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的结果，或任何面状台阵的结果 | 4 秒 | 0.2 GB | 1 MB |

## 怎样运行

做完快速示例后运行；也可以换成自己面状台阵的配置文件：

```bash
bash examples/methods/python/run.sh /path/to/quick /path/to/figures
python examples/methods/python/my_figure.py my.yaml my_figure.png --depth 0.4 --from -4.5 -2 --to 4.5 1.5
```

最核心的部分很短。下面这段画 1 km 深的模型：

```python
import matplotlib.pyplot as plt
import numpy as np
from swant import api

cfg = api.load_config("/path/to/quick/config.yaml")
lon, lat, depth, model = api.read_model(cfg)       # model["vs_kms"][经度, 纬度, 深度]
k = np.argmin(abs(depth - 1.0))
plt.pcolormesh(lon, lat, model["vs_kms"][:, :, k].T, cmap="viridis_r", shading="gouraud")
plt.colorbar(label="Vs (km/s) at %g km" % depth[k])
plt.savefig("vs_1km.png")

curves = api.read_dispersion(cfg)                  # 一张表：sta1, sta2, frequency_hz, c_kms, u_kms, ...
print(len(curves), "velocities, columns:", curves.dtype.names)
```

## 应该看到什么

![用 Python 画的互相关、相速度、平面图和垂直剖面](../../examples/methods/python/figures/my_figure.png)

*(a) 按台间距分组平均的互相关，叠加两个速度的到时。(b) 所有台对的相速度、中位数和参考曲线。(c) 0.4 km 深的 Vs，三角形是台站。(d) 沿黑线的 Vs 剖面。*

`my_figure.py` 里编号的几段互不依赖，留下需要的就行。互相关的频段（`BAND`）、等速度线（`SPEEDS`）、深度和剖面的两端，都要按自己的台阵改。

## 哪些不能信

- 没有射线经过的地方。脚本取颜色范围时不算 `dws` 为 0 的节点，但仍把整个模型画出来；要看的是有台站的那一片。
- 光滑图上的细微变化。节点之间的颜色是插值出来的，本身不含信息。

**相关页面**：[Python 函数](../api.zh.md) · [输出文件](../files.zh.md)
