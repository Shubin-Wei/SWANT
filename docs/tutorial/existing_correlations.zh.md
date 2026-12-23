# 用现成的互相关（选做）

中文 | [English](existing_correlations.md)

公开数据集常常只给互相关，不给记录。`swant cc` 可以从 SAC 文件读入互相关，每个台对一个文件，后面各步不变。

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

查看 `swant cc` 的日志和 `2_cc/figures/phase_convention.png`：程序量出各台对共有的相位，与你写明的约定比较。出现 WARNING 表示数据显示的是另一种约定，应核对数据来源并改正设置。数据定不下来时，日志也会写明。

Love 波加上 `--wave love`，横向互相关（TT）由 `--correlations` 给出，径向互相关（RR）填到 `correlations.folder_rr`。

这时没有子叠加，因此速度没有误差，`disp.max_jackknife_rel` 这条判据不起作用。原理和约定的核对办法见[方法第 3 节](../methods/3_correlation.zh.md#读入现成的互相关correlationsfolder)，设置见[参数](../parameters.zh.md#correlations代替第-1-步)。
