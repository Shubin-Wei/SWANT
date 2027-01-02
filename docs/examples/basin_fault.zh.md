# 盆地和断裂带的三维 Vs

中文 | [English](basin_fault.md)

本算例用 100 个台站（台间距 1.5 km）对一个沉积盆地、一条断裂带和一个花岗岩体成像，深度在三公里以内。记录是合成的，所以结果可以与真实模型对比。各步和各图的说明见[使用指南](../guide/data.zh.md)，本页只给出不同的设置和结果。

用 12 个核，生成记录约需 5 分钟，得到模型约需 4 分钟。

## 模型与记录

`swant example` 计算各台站两天的噪声记录：

```bash
swant example dense -o dense
```

速度取自文献中的实测值：

- 围岩：[Boore 和 Joyner（1997）](https://doi.org/10.1785/BSSA0870020327)的一般岩石剖面，0.5 km 处 2.2 km/s，3 km 处 3.1 km/s；
- 盆地：地表 0.5 km/s，每公里增加 1 km/s，深 0.6 km（[Yoshimoto 和 Takemura，2014](https://doi.org/10.1186/1880-5981-66-100)）；
- 花岗岩：2.8–3.5 km/s，顶面深 0.3 km（[Boness 和 Zoback，2004](https://doi.org/10.1029/2003GL019020)）；
- 断裂带：宽 1.5 km，速度比围岩最多低 45 %（[Cochran 等，2009](https://doi.org/10.1130/G25306A.1)）。

![台站分布图](../figures/dense/stations.svg)

*100 个台站。*

## 设置

```bash
swant init -o dense.yaml --raw dense/raw --stations dense/stations.txt \
    --out dense_output --velocity 0.4 3.4
```

`--velocity` 给出预期的最慢和最快面波速度，单位 km/s。近地表较软时，第一个值要取低，约为软层横波速度的 0.9 倍。

两条剖面，一条垂直于断裂，一条沿断裂。台站是虚构的，所以不画地形：

```yaml
plots:
  relief: null
  section_lines: [[104.938, 35.024, 105.067, 34.986], [104.999, 34.946, 105.044, 35.047]]
```

```bash
swant clean -c dense.yaml
swant cc -c dense.yaml
swant disp -c dense.yaml
swant inv -c dense.yaml
```

## 频散

![台阵谱和参考曲线](../figures/dense/fj_reference.svg)

*F-J 谱和参考曲线（黑线）。虚线：能测量的最大波长，为最长台间距的一半。*

在 1.3 s 附近，能量脊分成两支：较慢的来自围岩，较快的来自花岗岩，而穿过盆地的路径比两者都慢。一条曲线不可能同时符合所有路径，`log.txt` 也提示参考曲线与测得的群速度不一致。不过在每个周期，参考曲线与相速度中位数相差都在 6 % 以内，足以确定整周数。差别更大时，使用[分区参考](../guide/dispersion.zh.md#分区参考)。

![所有台对的频散曲线](../figures/dense/dispersion.svg)

*所有台对的群速度（左）和相速度（右），参考曲线（红），中位数和一倍标准差（黑）。*

## 结果与真实模型对比

![六个深度的 Vs](../figures/dense/slices.svg)

*六个深度的 Vs，每张图各有色标。*

图中可以看到盆地和断裂带（低速）以及花岗岩体（高速）。盆地在 1 km 以下消失，断裂带延伸到更深处。

![两条剖面上的真实模型和反演结果](../figures/dense/true_sections.svg)

*两条剖面上的 Vs：每组上图为真实模型，下图为反演结果。*

真实模型在 `dense/true_model.csv` 中，各列为经度、纬度、深度和 Vs。这张图由网站的脚本画出，不在 `dense_output` 里。

盆地、断裂带和花岗岩体都出现在正确的位置。0.2–1 km 之间，结果与真值的均方根差在盆地外为 5–13 %，在盆地内为 12–24 %。有三处差别，是面波成像共有的：

- **近地表。** 最短波长为 0.6 km，约 0.2–0.3 km 以浅只能得到平均速度。真实速度在这里随深度快速增大，所以地表的结果偏快。
- **界面变得平缓。** 盆地底面和岩体侧面都被平滑。
- **深部减弱。** 约 2 km 以下，波长远大于断裂带的宽度，断裂带逐渐看不清。

## 分辨率与误差

```bash
swant checker -c dense.yaml --size 3
swant resolution -c dense.yaml --errors
```

![格子为 3 km 的棋盘检验](../figures/dense/checker.svg)

*输入的棋盘和六个深度恢复的结果，百分数为恢复的幅度比例。*

3 km 的格子是台间距的两倍，在 0.6 km 以浅恢复了 83 % 左右的幅度，在 3 km 深处恢复了 38 %。大部分地方的标准差为 2–4 %，盆地内要大几倍：短周期时，两台之间最快的路径会绕开盆地，所以穿过盆地的路径很少。
