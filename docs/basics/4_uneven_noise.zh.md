# 4. 噪声不均匀，以及台阵内的噪声源

中文 | [English](4_uneven_noise.md)

读完这一页，你会知道噪声在某些方向更强时影响有多大，以及为什么台阵里面的噪声源是另一回事，而且更麻烦。

## 远处来的噪声，一侧更强

[第 1 页](1_noise_to_waves.zh.md)假设噪声从四面八方均匀地来。实际并非如此：海岸在一侧，城市在另一侧，季节也会使它变化（Stehly et al. 2006）。

第一个影响很容易看出来。从 A 到 B 的波来自 A 背后的源，从 B 到 A 的波来自 B 背后的源；哪一侧的源强，互相关的哪一半就高。单是*高低*不同并不要紧，因为速度是由时间算出来的。

第二个影响在*时间*上。走时之所以正确，靠的是连线附近各方向的源共同起作用，它们合起来的提前量是已知的。如果在这个范围里，噪声能量随方向变化，这个平衡就被打破，到时也跟着移动。

![噪声能量随方向的分布和速度误差](figures/4_noise_from_one_side.png)

*按长 4 个波长的路径计算。(a) 噪声能量随方向平缓变化，东侧为西侧的 4.5 倍；(b) 80 % 的能量来自一个 45° 的扇区；(c) SWANT 测得的相速度误差随路径方位的变化，缺点处为没有合格的测量值。脚本：`docs/scripts/basics_4_uneven_noise.py`。*

- **平缓的变化几乎没有影响。** 图 (a) 中能量相差 4.5 倍，误差仍不到 0.1 %。实际噪声从来不均匀，背景噪声成像却行得通，原因就在这里。
- **集中在一个窄方向的强噪声影响很大。** 图 (b) 中，*顺着*噪声方向的路径误差在 1 % 左右或更小；方向*偏开*一些的路径，误差可达 10 % 以上。这些路径的连线附近没有强源，记到的是那束斜着穿过来的波，看上去就偏快。误差超过半个周期后，整周数跳了一周（[第 3 页](3_phase_and_group.zh.md)），偏快又变成偏慢。

误差还与路径长度有关。噪声平缓变化时，它与路径所含波长数的平方成反比（Weaver et al. 2009；Froment et al. 2010），所以最短的路径受影响最大。

延长观测时间解决不了这个问题。天数多了，互相关里偶然的起伏会变小，但噪声还是从那一侧来，除非季节改变了它。

**怎样发现。** 面状台阵可以由互相关测出噪声的来向（*波束形成*）。另一个迹象是测得的速度随路径方位变化；岩石真正的各向异性也有类似表现，要对照噪声来向来区分。线状台阵无法判断噪声从哪里来。

## 源在台阵里面或旁边

台站之间有工厂、公路或瀑布时，情况就不同了。它发出的波不是掠过整个台阵的平面波，而是从一个点出发，走 r_A 到 A 台，走 r_B 到 B 台。于是互相关里出现一个到时

```math
t = \frac{|r_B - r_A|}{U}
```

U 为群速度。只有源在 A、B 连线的延长线上时，它才等于真实走时。在其他任何位置，两段距离之差都小于台距，到时**偏早**。

![没有和有台阵内噪声源时的互相关](figures/4_source_inside.png)

*13 个台站全部台对的互相关，按台距排列。(a) 只有远处的噪声；(b) 台阵内有一个源，占记录能量的 15 %。虚线为两台之间的波，圆点为这个源的波应当出现的位置。脚本同上。*

图 (b) 中，两台之间的波还在，但几乎每个台对都多出一个更早的到时。它们有三个特点：

- 没有共同的速度，散布在真实面波之前的整片区域；
- 叠加多少天都不会消失，因为源一直在同一个地方；
- 按方向加权也去不掉，因为对整个台阵来说，它没有统一的来向。

假到时与真实的波离得远，测量时可以避开；两者重叠，测出的速度就不对，通常偏快。

**可以怎么办。** 找出源的位置，看哪些路径受影响；如果它只在一部分时间活动，就去掉那些时间。布设之前，尽量避开大型机器，或者让它们落在台阵外面。

## 动手试试

两台相距 5 km，真实速度 2 km/s。把一个源放在不同的位置，看它在互相关里的到时，以及由此算出的速度：

```python
import numpy as np

a, b = np.array([-2.5, 0]), np.array([2.5, 0])  # two stations 5 km apart, on an east-west line
c = 2.0  # true velocity (km/s)
sources = {
    "far, in line with the stations": (-500, 0),
    "far, 20 degrees off the line": (-500 * np.cos(np.radians(20)), 500 * np.sin(np.radians(20))),
    "far, 45 degrees off the line": (-500 * np.cos(np.radians(45)), 500 * np.sin(np.radians(45))),
    "near, 1 km outside, in line": (-3.5, 0),
    "between the stations, off centre": (-1, 0.5),
    "halfway between them": (0, 1),
}
for name, at in sources.items():
    lag = abs(np.hypot(*(b - at)) - np.hypot(*(a - at))) / c
    speed = 5 / lag if lag > 1e-6 else np.inf
    print("%-33s arrives at %.2f s: looks like %.2f km/s" % (name, lag, speed))
```

```text
far, in line with the stations    arrives at 2.50 s: looks like 2.00 km/s
far, 20 degrees off the line      arrives at 2.35 s: looks like 2.13 km/s
far, 45 degrees off the line      arrives at 1.77 s: looks like 2.83 km/s
near, 1 km outside, in line       arrives at 2.50 s: looks like 2.00 km/s
between the stations, off centre  arrives at 0.98 s: looks like 5.12 km/s
halfway between them              arrives at 0.00 s: looks like inf km/s
```

各行依次是：远处、正在连线上；远处、偏 20°；远处、偏 45°；台站外侧 1 km、在连线上；两台之间、偏离中点；与两台等距。远处的源偏离连线，也会给出错误的速度。噪声来自四面八方时，这些贡献互相抵消；单独一个源，就没有别的源来抵消它。

## 在 SWANT 里

- 怎样测噪声的来向：[方法第 3 节](../methods/3_correlation.zh.md)；可选的相速度改正：[方法第 5 节](../methods/5_dispersion.zh.md#噪声源不均匀的改正仅相速度)
- 搜索台阵内和台阵旁的噪声源：[方法第 3b 节](../methods/3b_noise_sources.zh.md)
- 哪些情况没有改正，影响有多大：[局限](../methods/8_limits.zh.md)
- 下一页：[5. 由频散到横波速度](5_dispersion_to_vs.zh.md)

## 文献

- Stehly et al.（2006），一年之中噪声从哪里来：[doi:10.1029/2005JB004237](https://doi.org/10.1029/2005JB004237)
- Tsai（2009），噪声不均匀时的走时：[doi:10.1111/j.1365-246X.2009.04239.x](https://doi.org/10.1111/j.1365-246X.2009.04239.x)
- Weaver et al.（2009）、Froment et al.（2010），误差有多大：[doi:10.1121/1.3203359](https://doi.org/10.1121/1.3203359)、[doi:10.1190/1.3483102](https://doi.org/10.1190/1.3483102)
- Yao & van der Hilst（2009），测量噪声能量并作改正：[doi:10.1111/j.1365-246X.2009.04329.x](https://doi.org/10.1111/j.1365-246X.2009.04329.x)
- Zhang et al.（2022），台阵附近的噪声源：[doi:10.1016/j.jappgeo.2022.104755](https://doi.org/10.1016/j.jappgeo.2022.104755)

完整条目见[参考文献](../references.zh.md)。
