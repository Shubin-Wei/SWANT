# 5b. Love 波（`data.wave: love`）

中文 | [English](5b_love_waves.md)

**做什么。** Love 波使地面沿垂直于路径的方向水平振动，因此先把两个水平通道转到每条路径的横向，再像垂直分量那样测量。旋转要用到每个通道的真实方位角。

**怎样看结果好坏。** 与瑞雷波的检查项目相同，只是看 Love 波的图。有两件事在图上看不出来：方位角填错，以及短路径上横向分量里残留的瑞雷波。请把 `1_clean/data/stations_used.csv` 中的方位角与野外记录对照。

## 与瑞雷波不同的地方

Love 波的质点沿水平方向、垂直于传播方向振动，因此用两个水平通道合成的横向分量测量。这里没有提到的步骤与[第 2 节](2_cleaning.zh.md)至[第 5 节](5_dispersion.zh.md)相同。一次运行只测一种波，两种波各用一个配置和一个 `output_dir`。

1. **北、东分量**（`swant clean`；`swant/horizontals.py`）。同一台站的两个通道（`data.horizontal_channels`）的位置码、采样率须相同，通道代码只差最后一个字母。每个通道的方位角取自第一个给出它的来源：响应文件（`data.response`，StationXML，逐时段）、SAC 头段 `cmpaz`、以 `N`（0°）或 `E`（90°）结尾的代码。以 1、2 结尾的代码不说明方向，三处都没有时 clean 停止并列出台站。`stations_used.csv` 列出每台的方位角及其来源；只能靠通道代码判断方向的台站，日志给出警告：仪器不一定对准真北，罗盘给出的是磁北，还差一个磁偏角。由两道记录解出北、东分量（方位角为 a 的通道 r = N cos a + E sin a），两个通道不必垂直（夹角至少 30°）。只有两个通道都有数据的采样才有效。某一台的方位角差 δ 时，TT 中的 Love 波约乘以 cos δ，并混入瑞雷波能量。
2. **白化与互相关**（`swant cc`）。两个分量除以同一个谱：[第 3 节](3_correlation.zh.md)的谱，其中 |F| 换成 √(|N|² + |E|²)。N 与 E 的比值记录了振动方向，分别白化会破坏它。Lin et al. (2008) 用东分量的平滑谱去除两个分量；√(|N|² + |E|²) 不随坐标轴转动而变，结果也就与坐标轴方向无关。两个分量的时段剔除相同。每个子叠加的 NN、NE、EN、EE 再按大圆路径在两台各自的方位角旋转为横向–横向（TT）和径向–径向（RR）（Lin et al. 2008，式 1）。稳健叠加的权重由 TT 和 RR 一起求出，两者共用。`stack.h5` 中 `ccf` 是 TT，`ccf_rr` 是 RR；`2_cc` 的图画 TT。
3. **互相关中有什么。** 各向同性噪声中 Love 波和瑞雷波的功率为 P_L、P_R 时（Aki 1957；Haney et al. 2012；Takagi & Nishida 2022）

```math
\begin{aligned}
\mathrm{TT} &\propto P_L\,[J_0-J_2](k_L r) + P_R\,[J_0+J_2](k_R r) \\
\mathrm{RR} &\propto P_R\,[J_0-J_2](k_R r) + P_L\,[J_0+J_2](k_L r)
\end{aligned}
```

   J₀ + J₂ = 2 J₁(x)/x 比 J₀ − J₂ = 2 J₁′(x) 多衰减 1/x 倍，因此两种波功率相同时，TT 中的瑞雷波在 2 个波长处约为 Love 波的 8 %，4 个波长处约 4 %，并不为零。
4. **F-J 谱。** 由各阶贝塞尔函数的正交性，组合

```math
I(\omega,c) = \int\left[\mathrm{TT}\,J_1'(kr) + \mathrm{RR}\,\frac{J_1(kr)}{kr}\right] r\,\mathrm{d}r \propto P_L\,\frac{\delta(k-k_L)}{k}, \qquad k=\omega/c
```

   只含 Love 波，TT 和 RR 中的瑞雷波相互抵消（多分量 F-J：Hu et al. 2020）。只用 TT 时，在高于瑞雷波频散曲线的速度上留有一片宽的瑞雷波能量。在 50 台的合成互相关上，用 TT 和 RR 时没有一个频率的最高峰偏离 Love 波真值 5 % 以上；只用 TT 时，瑞雷波功率为 Love 波的 1、4、16 倍，偏离的频率分别占 0、12、60 %。用 `mfj` 时，因果谱的虚部乘以 Y₀、Y₂ 的同样组合后加入（Luo et al. 2022）。测线的局部参考用同一个积分。`disp.reference: model` 由模型预测 Love 波。从文件读入 TT 而没有 RR 时，必须用它或给一条曲线（[第 3 节](3_correlation.zh.md)）。
5. **两台法测量**用 TT。J₀ − J₂ 的远场相位与 J₀ 相同，[第 5 步](5_dispersion.zh.md#第-5-步相位走时)的 π/4 不变，但下一项是 +7/(8kr)，不是 −1/(8kr)，因此有限距离改正用 H₀⁽²⁾ − H₂⁽²⁾ = 2 H₁⁽²⁾′ 代替 H₀⁽²⁾。不改正时，c 在 2 个波长处偏低 0.55 %，3 个波长处偏低 0.25 %；Xie et al. (2023) 讨论了水平分量的这种偏差。这一步没有去除 TT 中的瑞雷波：两种波功率相同时，2 个波长处最多使 c 改变约 0.6 %，瑞雷波更强时更大（功率为 Love 波 4 倍的合成互相关：c 的误差中位数在 2–2.5 个波长处为 0.8 %，3–4 个波长 0.6 %，4–6 个波长 0.24 %）。需要时把 `disp.min_wavelengths` 提高到 4。

## Love 波不能用的功能

`disp.direction_correction` 会报错：噪声不均匀时，与路径斜交的瑞雷波也进入 TT，只用 TT 分不开两者。不画 `noise_direction.png`：各台对的横向不同，整个台阵的 TT 互相关合不成一个波束。
