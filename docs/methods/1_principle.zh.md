# 1. 为什么噪声互相关能得到面波

中文 | [English](1_principle.zh.md)

**讲什么。** 把两个台站记录的噪声做互相关，等于把其中一个台站变成虚拟震源：互相关里就有在两台之间传播的面波。本页给出后面各步都要用到的关系，以及它成立的条件。

**看什么图。** `2_cc/figures/ccf_sections.png`：到时随台距增大而远离零时延。`2_cc/figures/noise_direction.png`（面状台阵）：面波环上均匀，说明噪声接近理想情况；环只有一侧较强，速度就可能有偏差。

## 互相关与格林函数

噪声场为扩散场时（噪声源均匀分布在台站周围，或散射足够强），两台 A、B 记录的互相关对时间的导数正比于两台之间的格林函数及其时间反转（Snieder 2004；Wapenaar 2004；Wapenaar et al. 2010）：

```math
\frac{\mathrm{d}C_{AB}(\tau)}{\mathrm{d}\tau} \propto -G(\mathbf{x}_B,\mathbf{x}_A,\tau) + G(\mathbf{x}_B,\mathbf{x}_A,-\tau)
```

位于两台连线延长线上的源（稳相区）在叠加中同相相加，其他方向的源相互抵消。地表的源主要激发面波；面波沿地表扩散（振幅 ∝ 1/√r），在垂直分量的互相关中占主导，SWANT 旨在测量其中的基阶瑞雷波，高阶模式也可能有贡献。

横向均匀介质中相速度为 c(ω) 时，相距 r 的两台的互相关谱为（Aki 1957；Tsai & Moschetti 2010）

```math
C(r,\omega) \propto J_0\left(\frac{\omega r}{c(\omega)}\right)
```

SWANT 两处用到这一关系：台阵 F-J 谱（[第 4 节](4_reference.zh.md)）和两台法相位（[第 5 节](5_dispersion.zh.md)，远场形式 J₀(x) ≈ √(2/πx) cos(x − π/4)）。

## 测相速度为什么要先知道大概的速度

相位像钟的指针，只看得出指在哪里，看不出转了几圈。台距 10 km、频率 1 Hz 时，走时 4.0 s 和 5.0 s 的相位相同，速度却分别是 2.5 和 2.0 km/s。所以要先有大概的相速度，才能选定整周数。

群速度没有这个问题：它由波包的到时算出，不需要先知道准确的速度。它对测相速度有两点帮助：指明在什么时刻读相位；定出相速度曲线的*形状*。它定不了曲线的*高低*。记慢度 s_c = 1/c、s_u = 1/U，则（Bensen et al. 2007，第 4.2 节，式 8）

```math
s_c(\omega) = \frac{1}{\omega}\left[\int_{\omega_n}^{\omega} s_u(\omega')\,\mathrm{d}\omega' + \omega_n\,s_c(\omega_n)\right]
```

因此还必须知道某一个频率 ω_n 上的相速度，即锚点；只有群速度不能唯一确定相速度（[Boschi et al. 2013](https://doi.org/10.1093/gji/ggs023)）。锚点的慢度误差会带到其他频率，大小乘以 ω_n/ω。

**锚点从哪里来。** 低频的波长长，多一周或少一周，速度就差很多（约为波长与路径长度之比），选错容易看出，所以在测得的最低频率上定整周数，再向高频连续追踪。区域研究中，这个频率上的速度取自全球模型或已有的相速度图（Bensen et al. 2007；Lin et al. 2008）。密集台阵可以自己给出：F-J 谱把所有台对放在一起扫描相速度，直接得到平均曲线，只需给出搜索的速度范围（[第 4 节](4_reference.zh.md)）。SWANT 以这条曲线为参考，再逐个台对测量群速度和相速度（[第 5 节](5_dispersion.zh.md)）。缺少低频时，整周数的依据就较弱。

## 成立的条件

噪声源分布不均匀会使走时有偏差（Tsai 2009），SWANT 默认不做改正，结果在噪声接近各向同性时成立（面状台阵的改正 `disp.direction_correction` 见[第 5 节](5_dispersion.zh.md)）。台阵噪声的方向性看 `2_cc/figures/noise_direction.png`（[第 3 节](3_correlation.zh.md)）。

软层覆盖硬岩时高阶模式可能强于基阶，必须检查参考曲线（[第 4 节](4_reference.zh.md)）。
