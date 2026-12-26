# 互相关与叠加

中文 | [English](2_correlate.md)

```bash
swant cc -c my.yaml
```

这一步把记录切成小段，做谱白化，对每个台对计算互相关并叠加。叠加之后，两台之间传播的面波就显现出来。测 Love 波时，先把两个水平通道转到垂直于和平行于路径的方向。

## 找面波

`figures/ccf_sections.png` 把所有台对的互相关按台间距排列，分几个频带显示。台对不超过 200 个时，每个台对画一条波形；更多时按很窄的距离分箱平均，画成图像。

![四个频带的互相关随台间距的排列](../figures/tutorial/ccf_sections.png)

面波呈 V 字形：台间距越大到得越晚，正负时延两侧都有，落在速度范围的两条虚线之间。这里 0.3–1 Hz 很清楚，1–2 Hz 较弱，2 Hz 以上只在约 6 km 以内看得到。

| 看到什么 | 怎么办 |
|---|---|
| 某个频带没有 V 字 | 后面不用这个频带（`disp.fmin_hz`、`disp.fmax_hz`），或者增加天数 |
| V 字被截断，且该幅图的时延已到 `cc.maxlag_s` | 加大 `cc.maxlag_s` 和 `cc.segment_s` |
| 各个距离上都有竖条纹 | 在 `ccf_spectrum.png` 上找窄的谱线，把日志里建议的值写进 `cc.notch_hz` |

## 看噪声的方向

面状台阵的 `figures/noise_direction.png` 显示噪声从哪里来。半径是慢度，所以面波呈一个圆环。

![噪声的波束能量随方向和慢度的变化](../figures/tutorial/beam_power.png)

圆环各个方向都有能量，说明噪声来自四面八方，如这里的 (a) 和 (b)。只有一侧有能量时，可以考虑[改正单侧噪声的影响](../howto/noise_direction.zh.md)。

## 看是否随时间稳定

`figures/ccf_time_*.png` 显示几个台对随时间的变化。时钟正确、噪声平稳时，到时一直在同一个时延上。如果在某些日期跳动，查看那几天的记录，或者去掉这些日期。

互相关的算法见[方法 3](../methods/3_correlation.zh.md)。下一步：[测频散](3_dispersion.zh.md)。
