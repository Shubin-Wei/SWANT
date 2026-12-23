# 1. 为什么噪声互相关能得到面波

中文 | [English](1_principle.md)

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

## 成立的条件

噪声源分布不均匀会使走时有偏差（Tsai 2009），SWANT 默认不做改正，结果在噪声接近各向同性时成立（面状台阵的改正 `disp.direction_correction` 见[第 5 节](5_dispersion.zh.md)）。台阵噪声的方向性看 `2_cc/figures/noise_direction.png`（[第 3 节](3_correlation.zh.md)）。

软层覆盖硬岩时高阶模式可能强于基阶，必须检查参考曲线（[第 4 节](4_reference.zh.md)）。
