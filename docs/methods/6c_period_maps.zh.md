# 6c. 各周期的相速度、群速度分布图（`swant maps`）

中文 | [English](6c_period_maps.md)

**做什么。** 对每个周期、每种速度，用全部台对的走时反演一张该速度的分布图，不涉及深度。怎样运行、怎样看图、哪些不要解释：[画相速度和群速度分布图](../tutorial/velocity_maps.zh.md)。

## 方法

这是常用的单周期面波成像（Barmin et al. 2001；Lin et al. 2008）。每个周期的速度图 v 使下式最小：

```math
\min\ \frac{1}{S_W}\left\|W\,\frac{t_{\mathrm{obs}}-t(v)}{t_{\mathrm{obs}}}\right\|^2 + \frac{w^2}{n}\left\|D\,u\right\|^2 + \frac{d^2}{n}\left\|u\right\|^2,\qquad u=\frac{v-v_0}{v_0}
```

W 是 Huber 权重，S_W 是其平方和，w = `inv.weight`，d = `inv.damping`，n 是节点数；D 是相邻节点的一阶差分，按该周期中位波长的三分之一换算。参考值和起始值 v₀ 都取台对速度的中位数。它就是把 `swant inv` 的反演用在只有一层的模型上，这一层的速度就是所求的图，计算用的是同一套代码。

各家程序的做法有两处不同：

- **射线。** 这里与三维反演一样，用快速行进法在当前的速度图里重新追踪。Barmin et al.（2001）和 Lin et al.（2008）把射线固定为大圆，速度只变化百分之几时足够，在慢盆地及其周围则不够。
- **平滑。** 平滑强弱常取 L 曲线的拐角（Roux et al. 2016；Zigone et al. 2019；Magrini et al. 2022）。这里用 `inv.weight`，所有周期共用一个值。
未知数是三次 B 样条的系数，写出的是样条在节点上的值。

## 分辨率

`resolution_km` 是 Lin et al.（2008）按 Levshin et al.（2005）取的水平分辨率：对分辨率矩阵（Barmin et al. 2001 式 34）的一行拟合高斯函数，取两倍标准差，不小于网格间距。它与 `swant resolution` 对三维模型给出的水平分辨率是同一个量（[第 7 节](7_resolution.zh.md)）。`centre_offset_km` 是节点到这一行的中心的距离，与分辨率相比不小时，该值反映的是节点旁边的构造。`dws` 是走时对该节点的偏导数之和，远低于图上的一般水平或为 0 时，几乎没有射线经过，值由周围带出。数据完全分辨不了的节点，`resolution_km` 为 nan，图上用最近节点的值代替。

