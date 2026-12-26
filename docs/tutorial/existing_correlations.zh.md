# 读入现成的互相关

中文 | [English](existing_correlations.md)

许多公开数据集只给互相关，不给记录。`swant cc` 可以从 SAC 文件读入互相关，每个台对一个文件，后面各步照常运行，两种波都可以。

## 什么时候用

- 数据集只有互相关。
- 互相关已经用别的程序算好。

有原始记录时，用 SWANT 计算互相关更好：它保留的子叠加可以给出速度的误差。

## 步骤

1. 检查文件里有没有两个台站的位置和第一个采样点的时延，并且一个目录只放一种分量（[输入文件](../files.zh.md#现成的互相关)）。
2. 从论文或数据说明里查清文件存的是什么：互相关 C、−C、它的时间导数 dC/dt，还是 −dC/dt（经验格林函数）。
3. 写出配置文件：

   ```bash
   swant init -o my.yaml --correlations sac --stations stations.txt --out output
   ```

   并在里面说明文件存的是什么，这里是 −dC/dt；其他取值是 `C`、`minus_C` 和 `dC/dt`：

   ```yaml
   correlations:
     convention: minus_dC/dt
   ```

4. 从互相关开始，不需要运行 `swant clean`：

   ```bash
   swant cc   -c my.yaml
   swant disp -c my.yaml
   ```

然后从[所用方法的教程](../tutorial.zh.md)的反演一步接着做。Love 波加上 `--wave love`，横向互相关（TT）由 `--correlations` 给出，径向互相关（RR）填到 `correlations.folder_rr`；[联合反演](joint.zh.md)里两种都有。

## 看结果

`swant cc` 把各台对共有的相位与你填写的约定比较，结果写在日志和 `2_cc/figures/phase_convention.png` 里。出现 `WARNING` 表示数据更像另一种约定，应核对数据来源并改正设置。

- 约定填错会使所有走时偏四分之一或半个周期。差四分之一周期时，长 5 个波长的路径相速度偏 5 %，2 个波长的偏 12 %；差半个周期再加倍。
- 比较需要清楚的基阶，以及至少 20 个长 2–7 个波长的台对。达不到时，日志会写明无法判断。
- 没有子叠加就没有刀切误差，`disp.max_jackknife_rel` 不起作用。
- Love 波的 F-J 谱需要 TT 和 RR 两者。只有 TT 时，把 `disp.reference` 设为 `model` 或 `file`。

## 与真实速度对比

示例把[快速开始](../quickstart.zh.md)的互相关导出成 −dC/dt 的 SAC 文件，再读入两次，一次约定正确，一次错误（8 核 1 分钟，内存 0.5 GB）：

```bash
bash examples/methods/existing_correlations/run.sh ../swant_quick ../swant_existing 8
```

![同一台对的 C 与 −dC/dt；约定正确和错误时相速度的误差](../../examples/methods/existing_correlations/figures/existing_correlations.png)

*(a) 同一台对的互相关 C 和 −dC/dt，相差四分之一个周期。(b) 相速度的误差，中位数和 16–84 %：由记录得到的，由文件按正确约定得到的（两条线重合），按错误约定得到的。*

约定正确时，由文件得到的速度与由记录得到的相同，误差中位数为 0.6 %。约定错误时误差中位数为 13 %，曲线却仍然光滑，保留下来的值少了三分之一。

## 相关页面

- 约定怎样核对：[方法第 3 节](../methods/3_correlation.zh.md#读入现成的互相关correlationsfolder)
- 设置：[参数](../parameters.zh.md#correlations代替第-1-步)
