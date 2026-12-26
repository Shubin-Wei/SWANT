# 8. 台阵设计

中文 | [English](8_array_design.md)

出野外之前要做三个选择，每个选择决定图像的一个界限。

| 选择 | 决定什么 | 经验规则 |
|---|---|---|
| **孔径**：最远两台的距离 | 最大深度 | 深度约为最大台距的六分之一 |
| **台距**：相邻台站的间隔 | 最小的结构，以及最浅的深度 | 不要比所找的结构大很多 |
| **天数**：记录多久 | 互相关的质量 | 质量提高一倍，时间要四倍 |

从目标的深度和大小出发，推出其余的量。

![孔径、台距和记录时间各决定什么](../figures/manual/array_design.svg)

*(a) 长度不小于两个波长的台对所占比例，横轴为波长的三分之一；49 个台站的方形台阵，宽 3、6、12 km。(b) 三种台距下，各种大小的棋盘恢复的振幅；台阵宽 12 km，直射线，误差 1 %。(c) 随机噪声互相关的信噪比随记录时间的变化。*

## 孔径：能看多深

测相速度需要约两个波长的路径（[第 5 页](5_dispersion.zh.md#误差与质量控制)），而波反映的深度约为波长的三分之一（[第 1 页](1_noise_and_surface_waves.zh.md#面波能看到多深)）。设最大台距为 r<sub>max</sub>，

```math
\lambda_{\max} \approx \frac{r_{\max}}{2}, \qquad z_{\max} \approx \frac{\lambda_{\max}}{3} \approx \frac{r_{\max}}{6}
```

达到这一长度的台对只有少数，路径少，图像就差。图 (a) 中，宽 12 km 的台阵最大台距为 14.5 km，十分之一的台对能到达 1.7 km 深，即 r<sub>max</sub>/8。目标在 2 km 深处时，孔径宜取 15 到 20 km。

## 台距：能看多小、多浅

图 (b) 中，图案为台距的两倍时几乎完全恢复，为台距的一半时恢复约一半的振幅。波长是另一个限制：小于约一个波长的结构会偏弱（[第 7 页](7_resolution.zh.md#棋盘检验)）。两个限制中取较大的一个。因此台站加密并不会使深部更清楚，因为能到达深处的波本来就长。

浅部需要小台距还有一个原因：浅部靠高频来看，高频波传播几个波长就衰减了，只有相近的台对能记录到。

台站数量一定时，孔径大，台距就大。有两个做法可以兼顾：

- **让台距多样。** 不规则的位置给出许多不同的距离和方向；规则网格只重复少数几种。
- **能布面就不布线。** 面状台阵能看出噪声从哪里来，路径也相互交叉。测线用较少的台站就能得到一条剖面，但分辨不出从侧面来的噪声。

## 记录时间：有多清楚

面波随时间不断累加，随机噪声只按时间的平方根增长，因此信噪比与记录时间 t 的平方根成正比（[Sabra et al. 2005](https://doi.org/10.1121/1.2109059)；[Weaver & Lobkis 2005](https://doi.org/10.1121/1.1898683)）：

```math
\mathrm{SNR} \propto \sqrt{t}
```

图 (c) 是理想噪声的情形。实际要记录多少天，取决于当地噪声的强弱、地下的衰减和台站附近的干扰；路径越长、频率越高，需要的时间越长。两个已发表的例子：

- 城市里 5200 个台站，间距约 100 m：**三周**，瑞雷波 0.5–4 Hz，反映 1 km 以内（[Lin et al. 2013](https://doi.org/10.1190/geo2012-0453.1)）。
- 加州的区域台网：**一个月**，周期 7.5 s 和 15 s（[Shapiro et al. 2005](https://doi.org/10.1126/science.1108339)）。

台阵还在记录时，就先对头几天的数据做互相关。在需要的最大台距上已能看清面波，时间就够了。人为噪声随作息变化，所以要记录完整的天，最好是完整的周。

## 仪器

- **采样率：** 至少为所需最高频率的 2.5 倍（[第 2 页](2_cleaning.zh.md#降低采样率)）。
- **最低频率：** 仪器在该频率上要有响应。主频 5 Hz 的检波器对 0.3 Hz 的波响应很弱。
- **型号：** 所有台站相同；不同时要有响应文件。
- **Love 波：** 三分量，并测量每台仪器的方位角。

## 试一试

把 `xy` 换成计划中的台站位置，再给出估计的速度范围：

```python
import numpy as np

rng = np.random.default_rng(0)
xy = rng.uniform(0, 10, (50, 2))  # your stations: east and north (km)
slow, fast = 0.7, 3.2  # slowest and fastest phase velocity expected (km/s)

i, j = np.triu_indices(len(xy), 1)
r = np.hypot(*(xy[i] - xy[j]).T)
nearest = np.median([np.sort(np.hypot(*(xy - p).T))[1] for p in xy])
low, high = 2 * fast / r.max(), 2 * fast / nearest
print("longest pair %.1f km, neighbours %.2f km apart" % (r.max(), nearest))
print("two wavelengths fit from %.2f Hz (longest pair) and from %.1f Hz (neighbours)" % (low, high))
for f in (0.5, 1, 2, 4):
    for c in (slow, fast):
        pairs = np.sum(r >= 2 * c / f)
        print("%.1f Hz, %.1f km/s: depth about %.2f km, %4d pairs" % (f, c, c / f / 3, pairs))
```

```text
longest pair 13.6 km, neighbours 0.75 km apart
two wavelengths fit from 0.47 Hz (longest pair) and from 8.6 Hz (neighbours)
0.5 Hz, 0.7 km/s: depth about 0.47 km, 1018 pairs
0.5 Hz, 3.2 km/s: depth about 2.13 km,    4 pairs
1.0 Hz, 0.7 km/s: depth about 0.23 km, 1160 pairs
1.0 Hz, 3.2 km/s: depth about 1.07 km,  447 pairs
2.0 Hz, 0.7 km/s: depth about 0.12 km, 1213 pairs
2.0 Hz, 3.2 km/s: depth about 0.53 km,  962 pairs
4.0 Hz, 0.7 km/s: depth about 0.06 km, 1220 pairs
4.0 Hz, 3.2 km/s: depth about 0.27 km, 1145 pairs
```

速度与台阵同样重要。在 0.5 Hz，速度慢（0.7 km/s）时几乎所有台对都够长，速度快（3.2 km/s）时只有 4 个。设计时按目标深度处预计的速度计算。这里的台对数是上限，因为有些台对得不到清楚的面波。

`swant init` 怎样由台站位置推出频带和其他设置，见[初始化怎样给出建议值](../init_rules.zh.md)。

## 文献

- 可用的最短路径：[Luo et al.（2015）](https://doi.org/10.1093/gji/ggv043)
- 密集台阵：[Lin et al.（2013）](https://doi.org/10.1190/geo2012-0453.1)；区域台网：[Shapiro et al.（2005）](https://doi.org/10.1126/science.1108339)
