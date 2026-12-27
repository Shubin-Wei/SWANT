# 径向各向异性

中文 | [English](radial_anisotropy.md)

瑞雷波主要反映 Vsv，Love 波主要反映 Vsh。`swant joint` 用两种波的走时一起反演每个节点的 Vsv 和 Vsh/Vsv。它接在两种波各自的反演之后。

![三个深度的 Vsv 和径向各向异性](../figures/gallery/radial_anisotropy.svg)

*左：Vsv；右：径向各向异性；每行一个深度。径向各向异性为 200 (Vsh − Vsv)/(Vsh + Vsv)，单位 %；红：Vsh > Vsv；蓝：Vsh < Vsv。真实模型里两种符号各有一块，从地表到 1 km。*

## 命令

先把两种波各自反演完，[Love 波](love.zh.md)用自己的配置文件和输出目录。再在瑞雷波的配置里写上 Love 波的配置文件：

```yaml
joint:
  love_config: love.yaml
```

```bash
swant joint   -c rayleigh.yaml
swant checker -c rayleigh.yaml --size 2 --joint
```

两个配置里 `inv.data` 都必须是 `phase`，`data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs` 和 `inv.qs_reference_hz` 必须相同。结果在瑞雷波输出目录的 `5_joint/`。

示例从 36 个台站的合成互相关开始，8 核 9 分钟：

```bash
bash examples/methods/joint/run.sh ../swant_joint 8
```

## 看结果

先看数据是否需要各向异性。`5_joint/data/fit.csv` 给出各周期的拟合差，分三种情况：两种波各自反演、两种波共用一个 Vs、Vsv 加 Vsh/Vsv。

- 共用一个 Vs 与各自反演拟合得差不多：数据不需要各向异性。
- 共用一个 Vs 明显拟合得差，而 Vsv 加 Vsh/Vsv 与各自反演接近：数据需要各向异性。

## 说明

- 两次单独反演的模型相除，得不到 Vsh/Vsv，因为两种波反映的深度不同。
- `swant joint` 的日志写出两种波都能约束的最浅深度：瑞雷波取最短波长的 λ/3–λ/2，Love 波取 λ/6–λ/4，以较深者为准。比它浅的 Vsh/Vsv 不要解释。频带不够高时，各向同性的地下也会在那里得到不等于 1 的值，紧接着的下面几个节点还可能向相反方向偏几个百分点。
- 与 1 相差 3 % 以内的值不显著；Vp/Vs 和密度不清楚时，这个范围是 6 %。噪声集中来自一个窄的方向时，约为 9 %。
- 已发表的数值：一处古老造山带的地壳约为 −5 % 到 +15 %（[Acevedo et al. 2022](https://doi.org/10.5194/se-13-659-2022)）；一处油田的沉积层，约 220 m 以上平均 −10 %，220–600 m 平均 +15 %（[Tomar et al. 2017](https://doi.org/10.1093/gji/ggw480)）。模型远远超出这样的范围时，先查三点：那里是否有一种波的射线少得多（`dws_rayleigh`、`dws_love`），例如盆地边缘；数值是否来自别的深度（`ratio_depth_centre_km`）；是否有一种波测到了高阶模式。
- 最深的节点、只有一种波经过的地方，不作解释。
- 速度不同的薄层交替，也会使 Vsh > Vsv。

[与真实模型的对比](../validation/synthetic.zh.md#径向各向异性) · [与已发表模型的对比](../validation/published.zh.md#藏南径向各向异性) · [手册](../manual/6_inversion.zh.md) · [参数](../parameters.zh.md#jointswant-joint)
