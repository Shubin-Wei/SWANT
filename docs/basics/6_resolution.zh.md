# 6. 分辨率，以及棋盘检验能说明什么

中文 | [English](6_resolution.md)

读完这一页，你会知道台阵能看清多小的构造由什么决定，棋盘检验怎么看，以及哪些错误它看不出来。

## 分辨率由什么决定

反演得到的模型是地下的一张模糊照片，**分辨率**就是模糊的尺度。它由四样东西决定，其中最粗的一个说了算：

1. **路径**。构造的位置要靠互相交叉的路径来定。没有路径经过的地方，什么也不知道；路径都朝一个方向时，异常会沿路径拉长。
2. **波长**。波感受到的不是一条线，而是射线周围的一片区域。异常体比波长小得多时，波会绕过去，几乎不受耽搁。所以波长是水平分辨率的天然尺度。
3. **平滑**。它把每个异常摊到周围（[第 5 页](5_dispersion_to_vs.zh.md)）。
4. **数据误差**。误差越大，需要的平滑越强。

因此，同一个模型里各处的分辨率并不相同：台阵中间最好，边缘差；越深越粗，因为深部只有长波能看到，而能测长波的路径又少。

## 棋盘检验

它回答的问题是：*假如地下是这个样子，我看得出来吗？*

1. 设想一个地下模型，快慢方块相间排列；
2. 沿实际数据的路径计算走时，加上与实际数据同样大的误差；
3. 用与实际数据相同的设置反演；
4. 把结果与原来的图案对比。

![两种尺寸的棋盘](figures/6_two_sizes.png)

*64 个台站，台间距 2 km，直线路径，误差 1 %。上：边长 4 km 和 1 km 的图案；下：反演的结果，数字为恢复了多少幅度。脚本：`docs/scripts/basics_6_resolution.py`。*

大图案几乎完整地回来了。小图案只剩三分之一的幅度，方块也变了形：在这样的模型里，1 km 大小的构造不可信。

看棋盘结果时，注意三点：

- **多试几种尺寸。** 一种图案只说明它自己那个尺寸。有时小图案恢复得好，大图案反而恢复不出来（Lévêque et al. 1993），所以小尺寸的结果好，不能替大尺寸作保。
- **不仅看图案，还要看强弱。** 幅度只恢复一半，说明这个大小的真实异常约为模型中的两倍强。
- **看要解释的那个位置和深度**，不要只看整体平均。

## 棋盘看不出什么

棋盘的合成数据，用的是与反演相同的假定。假定如果有错，两边错得一样，就抵消了。所以它不能说明：

- **测量有没有错**：整周数选错、测到高阶模式、噪声不均匀（[第 3 页](3_phase_and_group.zh.md)、[第 4 页](4_uneven_noise.zh.md)）；
- **对地下的假定对不对**，例如 Vp/Vs；
- **没有考虑的物理过程有多大影响**。下图就是一例。

![同一个棋盘，分别用射线和波计算](figures/6_rays_and_waves.png)

*图案边长等于波长（2 km），都沿射线反演。(a) 真实图案；(b) 走时也沿射线计算，与通常的棋盘检验相同；(c) 用波的走时，波还会感受到路径两旁的介质（二维一阶散射）。脚本同上。*

通常的棋盘显示能恢复 65 % 的幅度，换成波的走时只剩 30 %。对于一个波长左右和更小的构造，用射线算的棋盘过于乐观；单条路径上差多少，见[局限](../methods/8_limits.zh.md#与波长差不多大的异常体)中的数字。`swant checker --waves` 用波的走时来算棋盘（[教程第 5 步](../tutorial/5_resolution.zh.md)）。

所以棋盘检验是必要的，但不充分。它恢复不出来的构造，不要解释；它恢复得出来的，还要数据本身没有错才行。

## 平均核

还有更直接的办法：对模型的每一点，算出它的值是地下哪一片区域的平均、各处占多大比重。这就是**平均核**（Backus & Gilbert 1968）。它直接给出以公里计的宽度和深度范围，不需要设计图案；还能看出错位，例如模型在 2 km 深处的值，其实主要来自 1.5 km。平均核与棋盘依据同样的假定，所以上面列的几条对它同样适用。

## 动手试试

一条 20 km 长的测线，16 个台站，四种图案尺寸，两种平滑权重：

```python
import numpy as np

rng = np.random.default_rng(0)
stations = np.sort(rng.uniform(0, 20, 16))  # a line of 16 stations, 20 km long
x = np.arange(0.1, 20, 0.2)  # cells of 0.2 km
i, j = np.triu_indices(16, 1)
# share of each cell in each path: the travel-time residual is the mean of the slowness change along the path
G = ((x > stations[i][:, None]) & (x < stations[j][:, None])).astype(float)
G, i, j = G[G.sum(axis=1) > 0], i[G.sum(axis=1) > 0], j[G.sum(axis=1) > 0]
G /= G.sum(axis=1, keepdims=True)
D = np.diff(np.eye(x.size), axis=0)  # differences of neighbours, for the smoothing
seen = G.sum(axis=0) > 0
for size in (5, 2.5, 1, 0.5):
    true = 0.1 * np.sin(np.pi * x / size)  # +-10 %, alternating every size km
    data = G @ true + 0.01 * rng.normal(size=len(G))
    for weight in (0.1, 1):
        found = np.linalg.solve(G.T @ G + weight**2 * D.T @ D, G.T @ data)
        share = np.sum(true[seen] * found[seen]) / np.sum(true[seen] ** 2)
        print("pattern of %.1f km, smoothing %.1f: %3.0f %% recovered" % (size, weight, 100 * share))
```

```text
pattern of 5.0 km, smoothing 0.1:  99 % recovered
pattern of 5.0 km, smoothing 1.0:  94 % recovered
pattern of 2.5 km, smoothing 0.1:  55 % recovered
pattern of 2.5 km, smoothing 1.0:  47 % recovered
pattern of 1.0 km, smoothing 0.1:  22 % recovered
pattern of 1.0 km, smoothing 1.0:  14 % recovered
pattern of 0.5 km, smoothing 0.1:   6 % recovered
pattern of 0.5 km, smoothing 1.0:   3 % recovered
```

各行依次为图案尺寸、平滑权重、恢复的幅度。平均台间距是一公里多。比它大得多的图案能恢复，小的恢复不了；平滑越强，丢掉的越多。

## 在 SWANT 里

- `swant checker` 和 `swant resolution` 怎样计算：[方法第 7 节](../methods/7_resolution.zh.md)
- 该试哪些尺寸，怎样解释：[教程第 5 步](../tutorial/5_resolution.zh.md)
- 下一页：[7. 台阵设计](7_array_design.zh.md)

## 文献

- Lévêque et al.（1993），指出棋盘检验会误导人的经典文章：[doi:10.1111/j.1365-246X.1993.tb05605.x](https://doi.org/10.1111/j.1365-246X.1993.tb05605.x)
- Rawlinson & Spakman（2016），层析成像中的敏感性检验：[doi:10.1093/gji/ggw084](https://doi.org/10.1093/gji/ggw084)
- Yoshizawa & Kennett（2002），面波感受到的范围有多宽：[doi:10.1046/j.1365-246X.2002.01659.x](https://doi.org/10.1046/j.1365-246X.2002.01659.x)
- Backus & Gilbert（1968），平均核：[doi:10.1111/j.1365-246X.1968.tb00216.x](https://doi.org/10.1111/j.1365-246X.1968.tb00216.x)

完整条目见[参考文献](../references.zh.md)。
