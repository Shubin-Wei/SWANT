# 6b. 瑞雷波与 Love 波联合反演（`swant joint`）

中文 | [English](6b_joint_inversion.md)

**做什么。** 把两种波的相速度走时放在一起反演，先求一个共用的 Vs，再在每个节点求 Vsv 和比值 γ = Vsh/Vsv。这个比值反映径向各向异性。

怎样运行、怎样判断数据需不需要各向异性、哪些不要解释：[瑞雷波与 Love 波联合反演](../howto/joint_inversion.zh.md)。

## 两个模型

两种波各自跑完 `swant inv` 后，`swant joint` 用两者的相速度走时求两个模型；网格、深度节点、起始模型、Vs 的平滑和迭代次数都用瑞雷波那次反演的：

1. **一个 Vs**：两种波共用一个各向同性的 Vs；
2. **Vsv 和 γ = Vsh/Vsv**：从上一个模型出发，每个节点的两个未知数都放开（径向各向异性）。先各向同性、再放开各向异性的做法同 Moschetti et al.（2010）；未知数取 γ 而不取 Vsh，可以直接对它平滑，不必拿两个分辨率不同的模型相除（Hu, Yao & Huang 2020）。

## 正演

在竖直对称轴的水平层状介质里，瑞雷波只与 Vsv 有关，与 Vsh 无关；Vp 和密度由 Vsv 换算（Brocher 2005 或 `inv.vp_vs_ratio`），取 Vph = Vpv、η = 1（同 Moschetti et al. 2010），所以瑞雷波的计算与 `swant inv` 相同。Love 波与 Vsh **和** Vsv 都有关，位移 u 满足

```math
\omega^2\int\rho\,u^2\,\mathrm{d}z = k^2\int\rho\,V_{sh}^2\,u^2\,\mathrm{d}z + \int\rho\,V_{sv}^2\,u'^2\,\mathrm{d}z
```

每层取厚度 h′ = γh、密度 ρ′ = ρ/γ、速度 Vsh，代入各向同性的 Love 波计算，得到的正是这个速度（ρh、ρVs²h、剪应力和各积分都不变）；与独立的有限元解相比，c 最多差 0.008 %。

偏导数也同样拆开：含 u² 的一项属于 Vsh，含 u′² 的一项属于 Vsv，于是 ∂T/∂Vsv = γ G_h + G_v，∂T/∂γ = Vsv G_h，G_h、G_v 分别是对 Vsh 和 Vsv 的导数。Hu, Yao & Huang（2020）略去 G_v，是一种近似，在 Vs 随深度增加较快的地方会低估各向异性。

## 目标函数

每轮迭代与[三维直接反演](6_inversion.zh.md#三维直接反演)相同（走时与模型不是线性关系，整步更新可能走过头，这时日志写 `update x 1 does not lower the objective`，并改试较短的一步，这是搜索步长的正常过程，不是出错），Vsv 和 Vsh 的改变量按同一比例限制在 0.5 km/s 以内，两者都限制在 Vs 上下限之间（日志给出碰到上下限的节点数），求

```math
\begin{aligned}
&\min\ \frac{s^2}{2}\left(\frac{\mathrm{MSE}_R}{\sigma_R^2}+\frac{\mathrm{MSE}_L}{\sigma_L^2}\right) + V_{sv}\ \text{的平滑和阻尼} + \gamma\ \text{的平滑和阻尼}, \\
&\frac{1}{s^2} = \frac{1}{2}\left(\frac{1}{\sigma_R^2}+\frac{1}{\sigma_L^2}\right)
\end{aligned}
```

MSE 是一种波相对残差的稳健加权均方，除以各自的数据个数，数据多的一种波不会左右结果（Julià et al. 2000，两类数据影响相等）；σ 是该波单独反演（`4_inv`）后的同一残差，即按各自能拟合到的程度定权重。γ 的平滑和阻尼与 Vsv 的形式相同，以 1 代替起始模型，权重为 `joint.gamma_weight` 和 `joint.gamma_damping`。半空间的 γ 固定为 1。γ 的阻尼取大时，最深的节点被拉向 1，那里真实的各向异性就看不到了。

## γ 能看到多深

`swant joint` 会算出最终模型里每个节点的 γ 来自哪些深度：让 γ 逐层整层改变，代入最后一次迭代的线性方程组（即[第 7 节](7_resolution.zh.md#平均核swant-resolution)的平均核在水平方向求和）。日志按深度给出中位数，`anisotropic_model.csv` 给出每个节点能收回均匀 γ 的多少（`ratio_share`），以及它所来自深度的中心和厚度（`ratio_depth_centre_km`、`ratio_depth_thickness_km`）。中心比节点浅时，该值重复的是上方的 γ。

这个深度主要由数据决定，而不是由平滑决定：γ 的两个权重都减到默认值的四分之一，中心只从 0.30 km 移到 0.35 km（面阵由 0.11 到 0.12 km）。对一根柱子，两种波都有 0.5–5 Hz 的速度，误差 0.2–1 %，除 γ 变化约 10 % 以外没有别的信息时，数据能把 γ 的方差减掉一半的深度，是最长 Love 波波长（速度 × 周期，见日志）的 0.3–0.5 倍；Vp 像钻孔资料那样离散时（[第 7 节](7_resolution.zh.md#vs-的误差swant-resolution---errors)），有几种情形浅到该波长的 0.04–0.2 倍。要看得更深，需要两种波更长的周期，也就是更大的台阵（台对间距至少两个波长）；计算中把最低频率减半，极限从 1.5–2.5 km 移到 6 km（模型底部）。其次是独立的 Vp 资料；减小权重没有用。
