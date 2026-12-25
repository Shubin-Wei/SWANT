# 读入现成的互相关

中文 | [English](existing_correlations.md)

## 做什么

公开数据集常常只给互相关，不给记录。`swant cc` 可以从 SAC 文件读入互相关，每个台对一个文件，后面各步不变。

## 什么时候用，什么时候不用

- 数据集只给互相关、不给记录，或者互相关已经用别的程序算好。
- 有原始记录时不要这样做：用 `swant cc` 计算还能得到子叠加，速度的误差要靠它。

## 怎么跑

1. 检查文件里有没有需要的内容：两个台站的位置、第一个采样点的时延，并且一个目录只放一种分量（[输入文件](../files.zh.md#现成的互相关)）。
2. 弄清文件里存的是什么：互相关 C、−C、它的时间导数 dC/dt，还是 −dC/dt，即经验格林函数。数据集的论文或说明里会写。选错会使所有走时偏四分之一或半个周期，SWANT 不替你猜。
3. 写出配置，再填好其中的 `correlations.convention`：

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

4. 从互相关开始，不运行 `swant clean`：

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

Love 波加上 `--wave love`，横向互相关（TT）由 `--correlations` 给出，径向互相关（RR）填到 `correlations.folder_rr`。

## 看哪张图，怎样判断

查看 `swant cc` 的日志和 `2_cc/figures/phase_convention.png`：程序量出各台对共有的相位，与你写明的约定比较。出现 WARNING 表示数据显示的是另一种约定，应核对数据来源并改正设置。数据定不下来时，日志也会写明。

核对的原理见[方法第 3 节](../methods/3_correlation.zh.md#读入现成的互相关correlationsfolder)。之后按[教程](../tutorial/2_correlate.zh.md)看 `2_cc` 和 `3_disp` 的图。

## 局限

- 没有子叠加，因此没有 c 和 U 的刀切误差，`disp.max_jackknife_rel` 不起作用，也没有随时间变化的图。互相关之前的处理（白化、仪器响应）无从检查。用差分求出的导数相位不变，但高频变弱（中心差分为 sin(ωΔt)/(ωΔt)），还原成 C 后仍是如此，靠近采样率一半的频率上 c 会有小的变化。只有 TT、没有 RR 的 Love 波不能用 F-J 参考曲线（[第 5b 节](../methods/5b_love_waves.zh.md)），`disp.reference` 须设为 `model` 或 `file`。
- 约定写错时，差四分之一周期在 2 个波长处使相速度偏 12 %，5 个波长处偏 5 %；差半个周期再加倍。
- 核对需要清楚的基阶，以及至少 20 个长 2–7 个波长的台对。达不到时定不下来，速度只能以你写明的约定为准。

## 相关页面

- 示例：[读入现成的互相关](../examples/existing_correlations.zh.md)
- 从 SAC 文件读入互相关的示例：[联合反演](../examples/joint.zh.md)
- 文件里要有什么：[输入文件](../files.zh.md#现成的互相关)
- 设置：[参数](../parameters.zh.md#correlations代替第-1-步)
- 在哪些数据上试过：[检验到什么程度](../tests.zh.md)
