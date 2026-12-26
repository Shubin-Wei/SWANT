# 读入现成的互相关

中文 | [English](existing_correlations.md)

许多公开数据集只给互相关，不给记录。`swant cc` 可以从 SAC 文件读入互相关，每个台对一个文件，后面各步照常运行。

## 什么时候用

- 数据集只有互相关。
- 互相关已经用别的程序算好。

有原始记录时，用 SWANT 计算互相关更好：它保留的子叠加可以给出速度的误差。

## 怎么跑

1. 检查文件里有没有两个台站的位置和第一个采样点的时延，并且一个目录只放一种分量（[输入文件](../files.zh.md#现成的互相关)）。
2. 从论文或数据说明里查清文件存的是什么：互相关 C、−C、它的时间导数 dC/dt，还是 −dC/dt（经验格林函数）。
3. 写出配置，并填好其中的 `correlations.convention`：

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

4. 从互相关开始，不需要运行 `swant clean`：

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

Love 波加上 `--wave love`，横向互相关（TT）由 `--correlations` 给出，径向互相关（RR）填到 `correlations.folder_rr`。

## 看结果

`swant cc` 把各台对共有的相位与你填写的约定比较，结果写在日志和 `2_cc/figures/phase_convention.png` 里。出现 `WARNING` 表示数据更像另一种约定，应核对数据来源并改正设置。

## 注意

- 约定不能填错。填错会使所有走时偏四分之一或半个周期：差四分之一周期时，路径长 2 到 5 个波长的相速度偏 12 % 到 5 %，差半个周期再加倍。
- 比较需要清楚的基阶，以及至少 20 个长 2–7 个波长的台对。达不到时，日志会写明无法判断。
- 没有子叠加就没有刀切误差，`disp.max_jackknife_rel` 不起作用。
- Love 波的 F-J 谱需要 TT 和 RR 两者。只有 TT 时，把 `disp.reference` 设为 `model` 或 `file`。

## 相关页面

- 示例：[读入现成的互相关](../examples/existing_correlations.zh.md)
- 约定怎样核对：[方法第 3 节](../methods/3_correlation.zh.md#读入现成的互相关correlationsfolder)
- 设置：[参数](../parameters.zh.md#correlations代替第-1-步)
