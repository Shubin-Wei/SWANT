# 读入现成的互相关

中文 | [English](existing_correlations.md)

不少公开数据给的是互相关，不是记录。这个示例读入经验格林函数（−dC/dt）的 SAC 文件，就像别的程序写出的那样；并给出符号说错了会怎样。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的互相关，导出成 SAC 文件 | 1 分钟 | 0.5 GB | 0.05 GB |

## 怎样运行

做完快速示例后运行：

```bash
bash examples/methods/existing_correlations/run.sh /path/to/quick /path/to/existing 8
```

用自己的文件时，命令是：

```bash
swant init -o my.yaml --correlations /path/to/sac --stations stations.txt --out output
# 在 my.yaml 里设 correlations.convention：C、minus_C、dC/dt 或 minus_dC/dt
swant cc   -c my.yaml
swant disp -c my.yaml
```

脚本对同样的文件做两遍：一遍用正确的约定 `minus_dC/dt`，一遍用 `dC/dt`。

## 应该看到什么

![同一台对的 C 与 −dC/dt；约定正确和错误时相速度的误差](../../examples/methods/existing_correlations/figures/existing_correlations.png)

*(a) 同一台对的互相关 C 和 −dC/dt，相差四分之一个周期。(b) 相速度的误差，中位数和 16–84 %：由记录得到的，由文件按正确约定得到的（两条线重合），按错误约定得到的。*

- 约定正确时，由文件得到的速度与由记录得到的相同：误差中位数都是 −0.55 %，分别有 4274 和 4275 个值。
- 符号错了，速度偏快 13 %（中位数），只剩 2726 个值。曲线仍然光滑，单看曲线看不出问题。
- `swant cc` 会发现：它给出 WARNING，`2_cc/figures/phase_convention.png` 显示数据实际符合哪种约定。

## 哪些不能信

- 猜出来的约定。应到数据集的论文或说明里查，再与上面那张图核对。
- 速度的误差：文件里没有分段叠加，就算不出误差，`sigma_kms` 是空的。

**相关页面**：[读入现成的互相关](../howto/existing_correlations.zh.md) · [方法第 3 节](../methods/3_correlation.zh.md) · [Vsv 与 Vsh/Vsv](joint.zh.md)
