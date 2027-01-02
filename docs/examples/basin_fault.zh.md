# 盆地和断裂带的三维 Vs

中文 | [English](basin_fault.md)

本算例用 100 个台站（台间距 1.5 km）对一个沉积盆地、一条断裂带和一个花岗岩体成像，深度在三公里以内。记录是合成的，所以结果可以与真实模型对比。各步和各图的说明见[使用指南](../guide/data.zh.md)，本页只给出不同的设置和结果。

用 12 个核，生成记录约需 4 分钟，得到模型约需 4 分钟。

## 模型与记录

`swant example` 计算各台站两天的噪声记录：

```bash
swant example dense -o dense
```

模型的形状参照这类地区的构造：断裂弯曲，倾角 65°；盆地在断裂旁最深，底面有一个断阶；岩体的轮廓不规则，顶面隆起。速度取自文献中的实测值：

- 围岩：[Boore 和 Joyner（1997）](https://doi.org/10.1785/BSSA0870020327)的一般岩石剖面，0.5 km 处 2.2 km/s，3 km 处 3.1 km/s；
- 盆地：地表 0.5 km/s，每公里增加 1 km/s，最深 0.6 km（[Yoshimoto 和 Takemura，2014](https://doi.org/10.1186/1880-5981-66-100)）；
- 花岗岩：2.8–3.5 km/s，顶面最浅处深 0.3 km（[Boness 和 Zoback，2004](https://doi.org/10.1029/2003GL019020)）；
- 断裂带：速度比围岩最多低 45 %，地表宽 1.5 km（[Cochran 等，2009](https://doi.org/10.1130/G25306A.1)），向下变窄（[Finzi 等，2009](https://doi.org/10.1007/s00024-009-0522-1)），沿走向强弱不一（[Yang 等，2014](https://doi.org/10.1002/2014JB011548)）；
- 整个模型：叠加 5 % 的小尺度随机起伏，其统计特征取自测井（[Savran 和 Olsen，2019](https://doi.org/10.1093/gji/ggz399)）。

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

参考曲线沿着一条连续的能量脊。穿过盆地的路径慢得多，即下图中灰线偏低的部分。在每个周期，参考曲线与相速度中位数相差都在 3 % 以内，足以确定整周数。台阵各部分差别更大时，使用[分区参考](../guide/dispersion.zh.md#分区参考)。

![所有台对的频散曲线](../figures/dense/dispersion.svg)

*所有台对的群速度（左）和相速度（右）（灰），中位数和一倍标准差（黑）。红线为参考曲线。*

## 结果与真实模型对比

![六个深度的 Vs](../figures/dense/slices.svg)

*六个深度的 Vs，每张图各有色标。*

图中可以看到盆地和断裂带（低速）以及花岗岩体（高速）。断裂的弯曲和盆地的轮廓都能辨认。盆地以下，断裂带延伸到约 2 km 深。

![两条剖面上的真实模型和反演结果](../figures/dense/true_sections.svg)

*两条剖面上的 Vs：每组上图为真实模型，下图为反演结果。*

真实模型在 `dense/true_model.csv` 中，各列为经度、纬度、深度和 Vs。这张图由网站的脚本画出，不在 `dense_output` 里。

盆地、断裂带和花岗岩体都出现在正确的位置。0.2–1 km 之间，结果与真值的均方根差在盆地外为 5–14 %，在盆地内为 15–31 %；1.5–3 km 之间为 3–7 %。有三处差别，是面波成像共有的：

- **近地表。** 最短波长为 0.6 km，约 0.2–0.3 km 以浅只能得到平均速度。真实速度在这里随深度快速增大，所以地表的结果偏快。
- **界面变得平缓。** 盆地底面在深度方向上被平滑，所以紧邻盆地之下的速度偏低。盆地底面的断阶和小尺度的随机起伏都看不出来。
- **深部减弱。** 约 2 km 以下，波长远大于断裂带的宽度，断裂带逐渐看不清。

## 分辨率与误差

```bash
swant checker -c dense.yaml --size 3
swant resolution -c dense.yaml --errors
```

![格子为 3 km 的棋盘检验](../figures/dense/checker.svg)

*输入的棋盘和六个深度恢复的结果，百分数为恢复的幅度比例。*

3 km 的格子是台间距的两倍，在 0.6 km 以浅恢复了 83 % 左右的幅度，在 3 km 深处恢复了 35 %。标准差在盆地外为 2–5 %，在盆地内 0.6 km 以浅为 30–50 %：短周期时，两台之间最快的路径会绕开盆地，所以穿过盆地的路径很少。
