# 测线

中文 | [English](line.md)

本教程用一条测线得到地下两公里以浅的剖面，共 81 个台站，台间距 200 m。测线穿过的地下结构与[密集台阵](dense.zh.md)相同，结果同样可以与真实模型对比。与其他教程相同的步骤，这里只列出命令。

用 10 个核，生成记录约需 5 分钟，得到模型约需 7 分钟。

## 记录

```bash
swant example line -o line
```

测线长 16 km，垂直于断裂：先经过围岩和花岗岩体，再经过断裂和盆地。

![台站分布图](../figures/line/stations.svg)

*81 个台站。*

## 配置文件

```bash
swant init -o line.yaml --raw line/raw --stations line/stations.txt \
    --out line_output --array line --velocity 0.4 3.4
```

`--array line` 带来三点不同：测线的每一段各有自己的参考曲线；反演时认为地下结构在垂直测线的方向上变化不大；结果画成剖面。

修改两处设置：

```yaml
inv:
  iterations: 50      # 这条测线的反演需要 25 次
plots:
  relief: null        # 台站是虚构的
```

## 预处理与互相关

```bash
swant clean -c line.yaml
swant cc -c line.yaml
```

![互相关函数随台间距变化的彩色图](../figures/line/ccf_image.svg)

*按台间距分段平均的互相关函数，1–2 s。*

比较图的左右两侧。测线只能测量沿测线方向的速度，也无法求出噪声的来向。如果一支明显较弱，说明噪声主要来自测线的一端，测得的速度只依靠少数噪声源。

## 频散测量

```bash
swant disp -c line.yaml
```

对于测线，`swant disp` 用一个沿测线移动的窗口计算台阵谱，每个台对使用所在那一段的参考曲线。

![沿测线的局部参考和六处的谱](../figures/line/fj_reference_local.svg)

*上：各频率的参考相速度沿测线的变化。下：六处的谱，实线为该处的参考曲线，虚线为整条测线的参考曲线。*

逐个查看下面的小图：实线应当沿着最慢的清楚能量脊。本例中，0–8 km 的岩石段符合这一点；盆地段在 0.8 Hz 以上能量脊较弱，`log.txt` 会列出这些位置，那里的参考曲线不如别处可靠。

![所有台对的频散曲线](../figures/line/dispersion.svg)

*所有台对的群速度（左）和相速度（右）。短周期的曲线分成两组：岩石上的较快，盆地内的较慢。*

## 反演

```bash
swant inv -c line.yaml
```

![沿测线的 Vs 剖面](../figures/line/sections.svg)

*沿测线的 Vs。*

`log.txt` 末尾的小结说明反演是否收敛。如果是因为用完了迭代次数而结束，就加大 `inv.iterations`，重新运行这条命令。

![相对起始模型的 Vs 变化](../figures/line/sections_change.svg)

*Vs 相对起始模型的变化。*

## 与真实模型对比

![沿测线的真实模型和反演结果](../figures/line/true_sections.svg)

*沿测线的 Vs：真实模型（上）和反演结果（下）。*

盆地和它陡峭的西缘位置正确。0.1–1 km 之间，结果与真实模型的均方根差为 8–17 %。

1 km 以下，结果中有一些真实模型没有的斑块，最明显的是 10–13 km 处盆地下方的高速斑块。原因有两个：

- **盆地边缘测得的速度偏高。** 强烈的速度差使噪声的波发生弯折，穿过盆地边缘的路径在 1.2–2 Hz 偏快约 5 %，反演把一部分误差放到了盆地下方。
- **波长较长。** 能达到 2 km 深度的波，波长约 5 km，与盆地和岩体的宽度相当。

:::{warning}
深部的斑块如果窄于约一个波长，尤其是位于近地表强烈速度差的下方时，不要解释为构造。
:::

## 分辨率与误差

```bash
swant checker -c line.yaml --size 2
swant resolution -c line.yaml --errors
```

![沿测线格子为 2 km 的棋盘检验](../figures/line/checker.svg)

*输入的棋盘（上）和恢复的结果（下）。测线的棋盘在深度方向上也正负相间。*

2 km 的格子在 0.2–2 km 之间能够恢复，到 3 km 已不能恢复。棋盘检验假定测量值正确，所以反映不出上面说的斑块。

![沿测线的 Vs 标准差](../figures/line/errors_sections.svg)

*Vs 的标准差。*

标准差大多为 10–20 %，是密集台阵的几倍，因为所有路径都沿同一个方向。

## 测线的局限

- 测线旁侧的结构也会出现在剖面中，看起来像在测线正下方。
- 无法求出噪声的来向和测线旁侧的噪声源。
- 无法测量方位各向异性。

## 下一步

- [各向异性](anisotropy.zh.md)：Love 波，以及快波方向。
- [分区参考](../features/dispersion.zh.md#分区参考)：局部参考曲线的设置。
