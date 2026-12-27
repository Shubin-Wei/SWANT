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
- `swant joint` 会在日志里写出两种波各自按最短波长估算的最浅约束深度（瑞雷波 λ/3–λ/2，Love 波 λ/6–λ/4）。浅于其中较深者的 Vsh/Vsv 不要解释；高频频带不够高时，即使介质各向同性，地表节点也会出现假各向异性。
- 与 1 相差 3 % 以内的值不显著；Vp/Vs 和密度不清楚时，这个范围是 6 %。噪声集中来自一个窄的方向时，约为 9 %。
- 地壳研究中的径向各向异性通常在约 ±10–15 % 以内，而细层状沉积或页岩因薄层等效或黏土定向可达更强的正值（约 +20–35 %）。特别极端的数值（例如 Vsh/Vsv 远低于 0.8 或远高于 1.4）通常是假象，常见原因有：在速度剧烈横向变化处（如沉积盆地与基岩边界）两种波的射线覆盖极不均衡、深度落在两种波约束范围之外（参考 `ratio_depth_centre_km`），或其中一种波认错了模式。解释前请核对 `dws_rayleigh`、`dws_love`、两种波各自的 `4_inv` 模型以及 `fit.csv`。
- 最深的节点、只有一种波经过的地方，不作解释。
- 速度不同的薄层交替，也会使 Vsh > Vsv。

[与真实模型的对比](../validation/synthetic.zh.md#径向各向异性) · [与已发表模型的对比](../validation/published.zh.md#藏南径向各向异性) · [手册](../manual/6_inversion.zh.md) · [参数](../parameters.zh.md#jointswant-joint)
