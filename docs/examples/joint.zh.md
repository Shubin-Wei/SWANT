# 径向各向异性

中文 | [English](joint.md)

瑞雷波主要反映 Vsv，Love 波反映 Vsh。两者不相等的地方（径向各向异性），只有把两种波放在一起反演才看得出来。这个示例里有两个这样的区域。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的互相关（SAC 文件），36 个台的 ZZ、TT、RR，含 2 % 的噪声 | 9 分钟 | 0.7 GB | 0.1 GB |

## 怎么跑

```bash
bash examples/methods/joint/run.sh /path/to/joint 8
```

层和构造与[快速示例](quick.zh.md#真实模型)相同。两个圆形区域的 Vsh 和 Vsv 不相等：盆地上方那个高 10 %，断裂带上那个低 10 %，都从地表到 1 km。互相关由 `examples/methods/joint/make_correlations.py` 按理论算出，以 SAC 文件读入，做法同[读入现成的互相关](existing_correlations.zh.md)。

与 `swant init` 建议值不同的设置都在 `run.sh` 里：`disp.fmax_hz: 4`，再高 F-J 谱的能量脊就断了（`3_disp/figures/fj_reference.png`）；`inv.grid_km: 0.7`，台间距的三分之一，代替更密的自动网格；`plots.dpi: 150`，节省时间。

## 结果

![联合反演：拟合、随深度的 Vsh/Vsv、真实与恢复的 Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*(a) 走时的拟合残差：每种波单独反演、两种波共用一个 Vs、两种波用 Vsv 和 Vsh/Vsv。(b) Vsh/Vsv 随深度的变化，两个区域和其余部分的中位数。(c–h) 真实与恢复的 Vsh/Vsv。*

- 一个 Vs 不能同时拟合两种波 (a)。放开 Vsh/Vsv 后，残差与每种波单独反演时相近。这是存在各向异性的依据，应当先看它，再看平面图。
- 0.3 km 以浅，两个区域的位置和强弱都对 (b, f)。再往下比值的分辨变差：+10 % 逐渐消失，−10 % 延伸得过深。
- 只用一个 Vs 的那一步可能打印 `NOT CONVERGED`：一个 Vs 拟合不了两种波，有些节点到了 Vs 的上下限。
- 两个区域以外，比值与 1 最多相差 0.03，所以这样小的差别不要解释。

## 相关页面

- [瑞雷波与 Love 波联合反演](../howto/joint_inversion.zh.md)
- [方法第 6b 节](../methods/6b_joint_inversion.zh.md)
- [Love 波与 Vsh](love.zh.md)
