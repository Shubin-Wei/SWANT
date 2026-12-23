# 噪声源不均匀（选做）

中文 | [English](noise_direction.md)

噪声主要来自一侧时，有些路径测得偏快，有些偏慢。对面状台阵，SWANT 可以估计能量的来向，并从瑞雷波相速度中扣除由此产生的偏差。

1. 看 `2_cc/figures/noise_direction.png`。能量几乎全部来自一两个扇区时，改正才有明显作用；环上强弱不均但变化平缓时，偏差本来就小。
2. 打开改正，重新测量。这一步的用时变为原来的二到五倍：

   ```yaml
   disp:
     direction_correction: true
   ```

   ```bash
   swant disp -c my.yaml
   ```

3. 与第一次的曲线比较（事先保存第一次的 `3_disp`）。`measurements.h5` 中有每个值扣除的偏差（`direction_bias`）和估计的能量（`noise_energy`）。

一个频率至少要有 90 个被接受的台对。改正假定噪声源在远处，台阵内部或近旁的强源不在其列。群速度、Love 波和测线不做改正。这项改正用合成数据和一个实测台阵检验过（[方法第 10 节](../methods/10_tests.zh.md)）；原理和影响的大小见[方法第 5 节](../methods/5_dispersion.zh.md#噪声源不均匀的改正仅相速度)。
