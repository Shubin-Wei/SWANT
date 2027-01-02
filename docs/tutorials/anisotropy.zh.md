# 各向异性

中文 | [English](anisotropy.md)

横波速度与振动方向和传播方向都有关。本教程用[区域台网](regional.zh.md)的同一批台站测量两种各向异性：

- **径向各向异性**：水平偏振（Vsh）与垂直偏振（Vsv）横波的速度差。除瑞雷波外，还需要 Love 波。
- **方位各向异性**：Vsv 随传播方向的变化。只需要瑞雷波。

请先完成区域台网教程，本页沿用其中的文件和文件夹。用 14 个核，除下载外约需 25 分钟。

## Love 波

Love 波在两个水平分量上测量（2 GB）。

```bash
swant download -o ta_horizontal --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --wave love --channel "LH[NE12]"
swant init -o love.yaml --raw ta_horizontal/waveforms --stations ta_horizontal/stations.csv \
    --response ta_horizontal/responses --out output_love --wave love
```

在 `love.yaml` 中设置与瑞雷波相同的频带和平滑权重，并使用瑞雷波的起始模型和其中的深度：

```yaml
disp:
  fmin_hz: 0.02
  fmax_hz: 0.15
inv:
  weight: 0.5
  start_model_file: output/4_inv/data/start_model.csv
  depths_km: [0, 5, 10, 15, 20, 30, 40, 50, 75, 100, 150, 200]
```

### 水平分量的方位

仪器方位偏转时，瑞雷波会混入 Love 波。`swant orient` 把每个台站与相邻台站比较。

```bash
swant clean -c love.yaml
swant orient -c love.yaml
```

![各台北向分量的方向](../figures/anisotropy/orientation.svg)

*各台北向分量所指的方向，相对于多数台站。*

本例没有需要核对的台站。西侧孤立的台站相邻台少，它的偏差在误差范围内。出现偏差时如何处理，见[水平分量的方位](../features/data.zh.md#水平分量的方位)。

### 测量与反演

```bash
swant cc -c love.yaml
swant disp -c love.yaml
swant inv -c love.yaml
```

![径向和切向互相关函数随台间距的变化](../figures/anisotropy/ccf_image.svg)

*径向分量（左，瑞雷波）和切向分量（右，Love 波）的互相关函数。*

![Love 波的台阵谱](../figures/anisotropy/fj_reference.svg)

*Love 波的 F-J 谱和参考曲线（黑线）。*

![Love 波的频散曲线](../figures/anisotropy/dispersion.svg)

*Love 波的群速度（左）和相速度（右）。*

这一步接受了 2933 个台对的 5.28 万个相速度。同一周期上，Love 波比瑞雷波快约 0.3 km/s。

![六个深度的 Vsh](../figures/anisotropy/slices.svg)

*由 Love 波得到的六个深度的 Vsh。*

## 径向各向异性

`swant joint` 把两种波的走时一起反演，得到 Vsv 和 Vsh/Vsv。在 `yellowstone.yaml` 中填入 Love 波的配置文件，并选定平面图的深度：

```yaml
joint:
  love_config: love.yaml
plots:
  slice_depths_km: [10, 20, 30, 40, 50, 75]
```

```bash
swant joint -c yellowstone.yaml
```

首先要看数据是否需要各向异性。`output/5_joint/data/fit.csv` 给出三种情形的走时残差：

- 两种波分别反演：瑞雷波 1.07 %，Love 波 1.34 %；
- 两种波共用一个 Vs：1.28 % 和 1.99 %；
- Vsv 加 Vsh/Vsv：1.10 % 和 1.27 %。

一个各向同性模型不能同时解释两种波；加入各向异性后，拟合与分别反演时一样好。所以这批数据需要各向异性。

![10、20 和 30 km 的 Vsv 和径向各向异性](../figures/anisotropy/radial.svg)

*Vsv（左）和径向各向异性（右）。红色：Vsh > Vsv；蓝色：Vsh < Vsv。*

![Vsv 和径向各向异性的剖面](../figures/anisotropy/radial_sections.svg)

*沿两条剖面的 Vsv 和径向各向异性。*

10–30 km 之间，几乎所有地方的 Vsh 都大于 Vsv，中位数为 3–7 %。Moschetti 等（2010，[doi:10.1038/nature08951](https://doi.org/10.1038/nature08951)）在美国西部的中下地壳得到相同的符号。

:::{warning}
只解释两种波都有约束的深度，范围写在 `log.txt` 中。本例上限约为 10 km，因为最短的波长为 20 km；下限为 46 km。地表和 46 km 以下的蓝色不在这个范围内；40 km 处的中位数为零。
:::

## 方位各向异性

`swant azimuthal` 用瑞雷波反演 Vsv，以及各深度方位各向异性的强度和快波方向。

```bash
swant azimuthal -c yellowstone.yaml
```

![六个深度的方位各向异性](../figures/anisotropy/azimuthal.svg)

*方位各向异性和 Vsv。短棒指向快波方向，长度为强度，即峰到峰变化的一半。*

路径分布不均匀和横向结构都会产生虚假的各向异性。因此 SWANT 用各向同性模型计算走时，再做一次同样的反演。只有各个方向几乎都有路径经过，并且强度超过虚假信号 95 % 水平的地方，才画短棒（`data/depths.csv`）。

- 10–20 km 只有四分之一的节点超过这一水平，不足以解释。
- 40 km 有 69 %、75 km 有 91 % 的节点超过，强度中位数分别为 0.5 % 和 0.8 %。

:::{warning}
40–75 km 的快波方向沿着黄石下方低速区的轮廓排列。强烈的速度差异也可能留下这样的图案，虚假信号检验不能完全排除。在给出地质结论之前，需要有独立的观测支持，例如横波分裂。
:::

## 下一步

- [验证](../validation.zh.md)：把阿拉斯加的方位各向异性、藏南的径向各向异性与已发表的模型对比。
- [方法：反演](../manual/6_inversion.zh.md)：两种反演的原理。
