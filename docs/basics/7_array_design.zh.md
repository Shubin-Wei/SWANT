# 7. 台阵设计

中文 | [English](7_array_design.md)

读完这一页，你可以在出野外之前估计：台阵多大、台站多密、观测多少天，分别能让你看到什么。

## 三个选择，三个限制

| 你来定 | 它决定 | 经验规则 |
|---|---|---|
| **孔径**，即最远两台的距离 | 能测的最长波长，也就是**最大深度** | 最长波长为最远台距的一半，深度为波长的三分之一 |
| **台间距** | 能看清的**最小构造**，以及浅部看得好不好 | 不要比想看的构造大很多 |
| **观测天数** | 互相关的**质量** | 信噪比提高一倍，时间要增加到四倍 |

先想清楚目标有多深、多大，其余的由此推出来。

## 孔径：能看多深

测相速度，路径要有两个波长左右（[第 3 页](3_phase_and_group.zh.md)）；一列波能看到波长三分之一左右的深度（[第 2 页](2_surface_waves.zh.md)）。两条合起来，能到的深度约为**最远台距的六分之一**。不过，这么长的台对只有少数几个，路径太少，成像不会好。

![孔径和台间距各决定什么](figures/7_aperture_and_spacing.png)

*(a) 49 个台站的方形台阵，宽度分别为 3、6、12 km：长度达到两个波长的台对所占的比例，横轴为波长的三分之一。(b) 12 km 宽的台阵，台间距不同时，各种尺寸的棋盘能恢复多少幅度（直线路径，误差 1 %）。脚本：`docs/scripts/basics_7_array.py`。*

图 (a) 中，12 km 宽的台阵最远台距为 14.5 km，有十分之一的台对能到 1.7 km 深，约为最远台距的八分之一。目标在 2 km 深时，孔径宜取 15–20 km。

也有研究把短到一个波长的路径用上（Luo et al. 2015），可以看得更深，但测量值的不确定性更大。

## 台间距：能看多细、多浅

图 (b) 中，图案比台间距略大时，幅度几乎全部恢复；方块只有台间距的一半时，大约还剩一半。具体数字与数据误差和平滑有关。这里的走时按射线计算，实际上一个波长左右和更小的构造，恢复得还要弱（[第 6 页](6_resolution.zh.md)）。两种限制同时存在，由较粗的那个决定。台站再密，也不会让深部更清楚，因为能到深部的波本来就长。

台间距还关系到**浅部**。浅部要靠高频来看，而高频波走不了几个波长就衰减掉了，只有离得近的台对才记得到。如果最近的两台与需要的最短波长相比还是太远，浅部就无从知道。

台站数量固定时，孔径和台间距互相牵制。有两个办法：

- **台距要有长有短。** 位置不规则时，台距和方向各不相同；规则网格的台距翻来覆去只有那几种。
- **条件允许时，布成面，不要布成线。** 面状台阵能看出噪声从哪里来（[第 4 页](4_uneven_noise.zh.md)），路径也互相交叉。测线用较少的台站就能得到一条剖面，但要假定地下在垂直测线的方向上没有变化，侧面来的噪声也认不出来。

## 天数：有多清楚

时间加长，波按比例越加越大，偶然的部分只按时间的平方根增长。所以信噪比与**时间的平方根**成正比（Sabra et al. 2005；Weaver & Lobkis 2005）。

![信噪比随时间的变化](figures/7_recording_time.png)

*两台相距 6 km，用随机噪声计算的互相关，两个频带，取 8 次试验的中位数；灰线为时间的平方根。脚本同上。*

图中的噪声是均匀的，而且一直存在。实际需要的时间更长，长多少没法事先算出来，要看噪声的强弱和来向、地下的衰减和台站受到的干扰。路径越长、频率越高，需要的时间越多。下面是两个已发表的例子：

- 城市里 5200 个台站，间距约 100 m，观测**三周**：得到 0.5–4 Hz 的瑞雷波，主要反映一公里以内（Lin et al. 2013）；
- 区域台网，用**一个月**的数据：得到穿过加州的短周期面波（Shapiro et al. 2005）。

头几天的数据收回来以后，先做互相关看看。需要的最远台距上能清楚地看到面波，时间就够了。人为噪声随时刻变化，所以要记录完整的一天，最好是完整的一周。噪声来向不均匀的问题，延长时间解决不了。

## 仪器和采样率

SWANT 要求采样率至少为最高频率的 2.5 倍。仪器在**最低**频率上也要有响应：5 Hz 的检波器对 0.3 Hz 的波反应很弱。没有响应文件时，所有台站要用同一种仪器。

## 动手试试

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

前两行是最远台距、相邻台站的距离，以及最长的台对和相邻的台对各从什么频率起容得下两个波长；下面各行是在给定的频率和相速度下，大约能看多深、有多少个台对够长。地下快和慢，差别很大：在 0.5 Hz，速度慢时几乎所有台对都够长，速度快时只有 4 个。目标较深时，按快的速度来设计。这里的台对数是上限，噪声和衰减还会去掉一部分。

## 在 SWANT 里

- `swant init` 按什么规则建议频带、时延和采样率：[初始化怎样给出建议值](../init_rules.zh.md)
- 准备输入文件：[教程第 0 步](../tutorial/0_prepare.zh.md)
- 棋盘检验要在反演之后才能做；想先用合成数据熟悉整个流程，从[快速开始](../quickstart.zh.md)入手

## 文献

- Lin et al.（2013），城市里的密集台阵：[doi:10.1190/geo2012-0453.1](https://doi.org/10.1190/geo2012-0453.1)
- Shapiro et al.（2005），区域台网：[doi:10.1126/science.1108339](https://doi.org/10.1126/science.1108339)
- Luo et al.（2015），短路径能不能用：[doi:10.1093/gji/ggv043](https://doi.org/10.1093/gji/ggv043)
- Sabra et al.（2005）、Weaver & Lobkis（2005），面波怎样随时间显现：[doi:10.1121/1.2109059](https://doi.org/10.1121/1.2109059)、[doi:10.1121/1.1898683](https://doi.org/10.1121/1.1898683)

完整条目见[参考文献](../references.zh.md)。
