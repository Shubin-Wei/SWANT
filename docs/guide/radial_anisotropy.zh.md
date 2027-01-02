# 6. 径向各向异性

中文 | [English](radial_anisotropy.md)

径向各向异性是水平偏振（Vsh）与垂直偏振（Vsv）横波的速度差。瑞雷波主要反映 Vsv，Love 波反映 Vsh，所以两种波都要测量，再用 `swant joint` 联合反演。

本页加入同一批台站的 Love 波。用 14 个核，除下载外约需 20 分钟。

## Love 波

Love 波在两个水平分量上测量（2 GB），需要单独的配置文件和输出目录。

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

然后用这个文件运行各步，其中 `swant orient` 检查[水平分量的方位](cleaning.zh.md#水平分量的方位)。

```bash
swant clean -c love.yaml
swant orient -c love.yaml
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

:::{note}
波长相同时，Love 波比瑞雷波反映的深度更浅。参考曲线的频带要根据 Love 波自己的台阵谱选取。
:::

## 联合反演

`swant joint` 用两种波的走时反演 Vsv 和 Vsh/Vsv。在 `yellowstone.yaml` 中填入 Love 波的配置文件，并选定平面图的深度：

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

*Vsv（上）和径向各向异性（下）。红色：Vsh > Vsv；蓝色：Vsh < Vsv。*

![Vsv 和径向各向异性的剖面](../figures/anisotropy/radial_sections.svg)

*沿两条剖面的 Vsv 和径向各向异性。*

10–30 km 之间，几乎所有地方的 Vsh 都大于 Vsv，中位数为 3–7 %。Moschetti 等（2010，[doi:10.1038/nature08951](https://doi.org/10.1038/nature08951)）在美国西部的中下地壳得到相同的符号。

:::{warning}
只解释两种波都有约束的深度，范围写在 `log.txt` 中。本例上限约为 10 km，因为最短的波长为 20 km；下限为 46 km。地表和 46 km 以下的蓝色不在这个范围内；40 km 处的中位数为零。
:::

:::{note}
- 两种波反映的深度不同，不能用两个单独反演的模型相除得到 Vsh/Vsv。
- Vsh/Vsv 与 1 相差不到约 5 % 时不应解释；Vp/Vs 和密度不清楚时，误差更大。
- 速度不同的薄互层也会使 Vsh 大于 Vsv。
- 两个配置文件中的 `data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs`、`inv.qs_reference_hz` 必须相同，`inv.data` 必须为 `phase`。
:::

[验证](../validation.zh.md)一页把藏南的径向各向异性与已发表的模型对比。
