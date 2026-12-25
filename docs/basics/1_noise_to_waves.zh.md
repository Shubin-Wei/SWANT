# 1. 从噪声到面波

中文 | [English](1_noise_to_waves.md)

读完这一页，你会知道地震噪声从哪里来，以及为什么把两个台站的噪声做互相关，就能得到从一个台传到另一个台的波。

## 噪声从哪里来

地面从来没有静止过。谁是主要的噪声源，要看频率（综述见 Bonnefoy-Claudet et al. 2006）：

- **约 0.5 Hz 以下：海洋。** 最强的噪声周期在 3–10 s，由迎面相遇的海浪产生，频率是海浪的两倍（Ardhuin et al. 2011）。
- **1 Hz 上下：风和当地天气。**
- **约 1 Hz 以上：人的活动。** 主要是交通和机器，强弱随昼夜、工作日和周末变化。

1 Hz 这条界线各地并不相同。它之所以重要，是因为频率决定能看多深（[第 2 页](2_surface_waves.zh.md)）：研究地壳靠的是海洋噪声，研究地表以下一公里以内，主要靠人的活动和风。

这些源大多作用在地面上；面波沿地表传播，随距离减弱得又比向地下扩散的体波慢。所以多数噪声记录里以面波为主。

## 两段看不出名堂的记录

图 (a) 是计算出来的一分钟噪声，两台相距 6 km，四周有 200 个源，各发各的随机信号。肉眼认不出任何一列波。不过，其中有些波先经过 A，几秒后才到 B，所以 B 的记录里藏着 A 的一部分，只是晚了一些，也很弱。

**互相关**就是用来找这种“晚到的副本”的：把一条记录错开一段时间（时延），与另一条逐点相乘再相加；每个时延都算一遍。两条记录在哪个时延上有共同的成分，和就在哪里变大。

![两个台站的噪声和互相关](figures/1_noise_to_wave.png)

*计算的噪声及其互相关。(a) A、B 两台一分钟的噪声；(b)–(d) 用 1 分钟、1 小时、10 小时噪声算出的互相关（黑），橙色为噪声均匀时的理论曲线。脚本：`docs/scripts/basics_1_noise.py`。*

只用一分钟，得到的几乎全是偶然的起伏。时间加长以后，每分钟都有的共同成分越加越大，偶然的部分却加不起来。到十小时，互相关已经与“噪声均匀地来自四面八方”时的理论曲线基本重合。里面有两列波：

- 正时延一侧，是从 A 传到 B 的波；
- 负时延一侧，是从 B 传到 A 的波。

效果就像在一个台站放了震源，由另一个台站记录。Shapiro & Campillo（2004）用实际噪声做到了这一点，台距从一百公里左右到两千多公里。

## 源在四面八方，为什么得到的是两台之间的波

噪声源并不都在两台的连线上，为什么出来的恰好是两台之间的走时？下图按源的方向把互相关拆开来看。

![按源的方向拆开的互相关](figures/1_source_directions.png)

*(a) 每个方向的源单独给出的互相关，红为正，蓝为负，纵轴是源的方向与两台连线的夹角；(b) 全部加起来的结果。脚本同上。*

- **源在连线的延长线上（0° 或 180°）**：波先后经过两台，时间差就是完整的走时。
- **源在正侧面（90°）**：波同时到达两台，时间差为零。
- **介于两者之间**：时间差等于走时乘以夹角的余弦。

再看曲线的形状。在 0° 和 180° 附近，曲线是竖直的：相邻的许多方向时间差几乎一样，加起来互相增强。在别的地方，时间差随方向变得很快，这个方向的波峰正好碰上那个方向的波谷，加起来就抵消了。最后留下的，是靠近连线的那些方向的贡献。这两片区域叫*稳相区*（Snieder 2004）。

由此可以知道两件事：

1. 噪声不必来自某个特定的地方，但要来自**许多方向**，而且要足够均匀，抵消才能起作用。不均匀会怎样，见[第 4 页](4_uneven_noise.zh.md)。
2. 与正好在连线上的源相比，稳相区里其他源的波到得略早一点。噪声均匀时，这个提前量是已知的，为八分之一个周期，测相速度时会把它算进去。

## 动手试试

计算 600 分钟的随机噪声：两台相距 4 km，波速 2 km/s，走时应为 2 s；互相关的最大值应当提前八分之一个周期（1 Hz 时为 0.12 s）。

```python
import numpy as np

rng = np.random.default_rng(0)
fs, seconds, c = 10, 60, 2.0  # samples per second, length of a window, wave speed (km/s)
a, b = np.array([-2, 0]), np.array([2, 0])  # two stations 4 km apart
f = np.fft.rfftfreq(fs * seconds, 1 / fs)
band = np.exp(-(((f - 1) / 0.3) ** 2))  # around 1 Hz

angle, away = rng.uniform(0, 2 * np.pi, 200), rng.uniform(20, 40, 200)  # sources all round, 20-40 km away
source = np.c_[away * np.cos(angle), away * np.sin(angle)]
to_a, to_b = (np.exp(-2j * np.pi * np.outer(f, np.hypot(*(source - s).T)) / c) for s in (a, b))

total = 0
for n in range(1, 601):
    noise = rng.normal(size=(f.size, 200)) + 1j * rng.normal(size=(f.size, 200))  # new noise in every window
    record_a, record_b = (noise * to_a).sum(axis=1), (noise * to_b).sum(axis=1)
    total = total + np.conj(record_a) * record_b * band
    if n in (1, 60, 600):
        x = np.abs(np.fft.irfft(total, 10 * fs * seconds))  # ten times finer than the samples
        late = x[100 * fs : 300 * fs].std()
        lag = np.argmax(x[: 100 * fs]) / fs / 10
        print("%3d min: largest at %.2f s, %.0f times the level at late lags" % (n, lag, x.max() / late))
```

```text
  1 min: largest at 1.80 s, 5 times the level at late lags
 60 min: largest at 1.84 s, 19 times the level at late lags
600 min: largest at 1.84 s, 79 times the level at late lags
```

输出的三行分别是用 1、60、600 分钟时最大值所在的时延，以及它是晚时延处起伏的多少倍。时延稳定在预期值附近；分钟数越多，波越明显地高出偶然的起伏。

## 在 SWANT 里

`swant cc` 对台阵的全部台对逐日做这件事。相乘之前，先把每段记录各频率的强弱拉平（*白化*），免得某一个频率独大；受强干扰的时段会去掉。

- 公式和成立的条件：[方法第 1 节](../methods/1_principle.zh.md)；分段、白化和叠加：[方法第 3 节](../methods/3_correlation.zh.md)
- 怎样运行、怎样看结果：[教程第 2 步](../tutorial/2_correlate.zh.md)
- 下一页：[2. 面波](2_surface_waves.zh.md)

## 文献

- Bonnefoy-Claudet et al.（2006），噪声的来源：[doi:10.1016/j.earscirev.2006.07.004](https://doi.org/10.1016/j.earscirev.2006.07.004)
- Ardhuin et al.（2011），海浪怎样产生噪声：[doi:10.1029/2011JC006952](https://doi.org/10.1029/2011JC006952)
- Shapiro & Campillo（2004），从噪声中得到瑞雷波：[doi:10.1029/2004GL019491](https://doi.org/10.1029/2004GL019491)
- Snieder（2004），稳相原理：[doi:10.1103/PhysRevE.69.046610](https://doi.org/10.1103/PhysRevE.69.046610)
- Wapenaar et al.（2010），入门教程：[doi:10.1190/1.3457445](https://doi.org/10.1190/1.3457445)

完整条目见[参考文献](../references.zh.md)。
