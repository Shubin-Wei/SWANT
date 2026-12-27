# 已算好的互相关

中文 | [English](existing_correlations.md)

很多公开数据只提供互相关，不提供原始记录。`swant cc` 从 SAC 文件读入，每个台对一个文件；以后各步与教程相同，不需要 `swant clean`。

![同一台对存成 C 和 −dC/dt，以及约定正确和错误时的速度误差](../figures/gallery/existing_correlations.svg)

*左：同一台对存成互相关 C 和 −dC/dt，两者相差四分之一周期。右：配置里的约定正确和错误时，相速度的误差（中位数和 16–84 %）。*

## 命令

```bash
swant init -o my.yaml --correlations sac --stations stations.txt --out output
```

按数据的说明，写明文件里存的是什么：

```yaml
correlations:
  convention: minus_dC/dt       # C、minus_C、dC/dt 或 minus_dC/dt（经验格林函数）
```

```bash
swant cc   -c my.yaml
swant disp -c my.yaml
swant inv  -c my.yaml
```

Love 波加 `--wave love`，用 `--correlations` 给横向互相关（TT），用 `correlations.folder_rr` 给径向互相关（RR）。文件需要哪些头段，见[文件](../files.zh.md#现成的互相关)。

示例把[两分钟的例子](../installation.zh.md#两分钟的例子)的互相关写成 SAC 文件，再读回来（8 核 1 分钟）：

```bash
bash examples/methods/existing_correlations/run.sh ../swant_quick ../swant_existing 8
```

## 说明

- 约定写错，全部走时会移动四分之一或半个周期，而曲线看起来仍然平滑。差四分之一周期时，五个波长的路径上相速度改变 5 %，两个波长时改变 12 %。示例文件存的是 −dC/dt。照实填写时误差中位数为 0.6 %；填成 `dC/dt`，相差半个周期，误差为 13 %。
- `swant cc` 会把数据的相位与约定比较，不一致时给出 `WARNING`。这需要至少 20 个距离为 2–7 个波长的台对。
- 叠加好的文件里没有分段叠加，所以没有刀切法误差。

[手册](../manual/3_correlation.zh.md) · [参数](../parameters.zh.md#correlations代替第-1-步)
