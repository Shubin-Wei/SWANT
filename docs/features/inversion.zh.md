# 反演

中文 | [English](inversion.md)

`swant inv` 把所有周期、所有台对的相速度走时放在一起，直接反演三维 Vs。结果图见[教程](../tutorials/regional.zh.md#反演)。本页介绍用同样的测量值进行的其他反演。

## 群速度

`swant disp` 同时测量相速度和群速度，反演使用相速度。群速度不需要确定整周数，所以参考曲线不准时受到的影响较小：参考曲线只用来限定寻找到时的范围（`disp.group_window`）。完全得不到参考曲线时，用一维模型代替（[参考曲线](dispersion.zh.md#参考曲线)）。

```yaml
inv:
  data: group                   # phase（相速度）、group（群速度）或 both（两者）
```

```bash
swant inv -c my.yaml
```

`output/4_inv/data/residuals.csv` 列出两种速度在每个周期的残差。

:::{note}
相速度更准确，探测深度也更大。群速度只在台间距达到三个波长时测量（`disp.group_min_wavelengths`），所以缺少最长的周期。在[密集台阵](../tutorials/dense.zh.md)的例子中，群速度到 2 s 为止，相速度到 3 s；只用群速度得到的模型在 1 km 以下偏慢 15–35 %。
:::

## 两步法反演

两步法先求出每个周期的速度图，再把每个格点的频散曲线反演为 Vs 剖面。需要与用这种方法得到的已发表模型对比时使用，只适用于面阵。

```bash
swant maps -c my.yaml           # 在 swant disp 之后
swant twostep -c my.yaml
```

![两步法得到的六个深度的 Vs](../figures/features/twostep.svg)

*密集台阵的两步法反演结果。*

模型在 `output/5_twostep/data/vs_model.csv`，格式与 `swant inv` 的结果相同。台阵以外和有效周期少于三个的格点留空。

:::{note}
两步法对速度图和剖面分别作平滑，较小的结构会减弱。每个格点单独反演，所以近地表的结果比 `swant inv` 噪声大；长周期的走时较少时，深部也不可靠。
:::

## Love 波

Love 波给出 Vsh，即水平偏振的横波速度。它需要单独的配置文件和输出目录：

```bash
swant init -o love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

用这个文件依次运行 `swant clean`、`swant orient`、`swant cc`、`swant disp` 和 `swant inv`。每一步见教程[各向异性](../tutorials/anisotropy.zh.md)。

:::{note}
波长相同时，Love 波比瑞雷波反映的深度更浅。参考曲线的频带要根据 Love 波自己的台阵谱选取。
:::

## 径向各向异性

瑞雷波主要反映 Vsv，Love 波反映 Vsh。`swant joint` 用两种波联合反演 Vsv 和 Vsh/Vsv。先分别完成两种波的反演，再运行：

```yaml
joint:
  love_config: love.yaml        # 写在瑞雷波的配置文件中
```

```bash
swant joint -c rayleigh.yaml
```

![三个深度的 Vsv 和径向各向异性](../figures/anisotropy/radial.svg)

*[教程](../tutorials/anisotropy.zh.md#径向各向异性)中的 Vsv（左）和径向各向异性（右）。*

从 `output/5_joint/data/fit.csv` 可以看出数据是否需要各向异性：如果需要，两种波共用一个 Vs 时的拟合明显差于各自单独反演，而用 Vsv 和 Vsh/Vsv 时的拟合与单独反演接近。

:::{note}
- 两种波反映的深度不同，不能用两个单独反演的模型相除得到 Vsh/Vsv。
- Vsh/Vsv 与 1 相差不到约 5 % 时不应解释；Vp/Vs 和密度不清楚时，误差更大。
- 速度不同的薄互层也会使 Vsh 大于 Vsv。
- 两个配置文件中的 `data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs`、`inv.qs_reference_hz` 必须相同，`inv.data` 必须为 `phase`。
:::

## 方位各向异性

`swant azimuthal` 用瑞雷波的相速度走时反演每个深度的快波方向和强度，适用于区域台网。

```bash
swant azimuthal -c my.yaml      # 在 swant inv 之后
```

![两个深度的快波方向和强度](../figures/anisotropy/azimuthal.svg)

*[教程](../tutorials/anisotropy.zh.md#方位各向异性)中的快波方向（短线）和强度。*

各向同性模型没有分辨出的速度变化，看起来会像各向异性。这个命令会计算每个格点上这种假信号的大小，只有超过它的值才能解释。

:::{note}
短于 5 s 的周期不能使用。这个方法只在区域台网上检验过；周期较短时，噪声来向不均匀会产生同样大小的假各向异性。
:::

## 与波长相当的小结构

走时默认按射线计算。实际的波绕过小异常体后，波前会逐渐恢复，延迟比射线小，所以反演出的异常偏弱。使用下面的设置，SWANT 会在每个周期的速度图上求解波动方程：

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

先用射线反演，再把测量结果复制到新的输出目录，并用一份加上以上设置的配置文件运行：

```bash
mkdir -p output_waves
cp -r output/{1_clean,2_cc,3_disp} output_waves/
swant inv -c waves.yaml
```

![真实模型、射线结果和波动结果](../figures/features/wave_travel_times.svg)

*0.4 km 深处的 Vs 变化：真实模型、用射线、用波动方程。圆圈为两个真实的异常体，宽 1.5 和 3 km，速度低 15 %。较小的一个与波长相当。*

宽度不超过约两个波长的结构适合使用。结构更大时两种方法结果相同，射线更快。

:::{note}
- 最小的结构上应有约四个网格节点（`inv.grid_km`）。
- 使用波动方程时，整周数错误不会在残差中显示出来，要先检查参考曲线。
- 100 个台站、81 × 81 个节点最多需要 17 GB 内存。这个设置不能与 `data.topography` 同时使用；群速度总是按射线计算。
:::

## 衰减

在吸收能量的介质中，高频的波比低频的波稍快。给出横波的品质因子 Q，SWANT 就从速度中去掉这一部分：

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]    # [深度 km, 横波 Q]，或一个数
  qs_reference_hz: 1                    # Hz，所得 Vs 对应的频率
```

在松软地层上使用很宽的频带时，或者要与测井、室内试验（频率高得多）的 Vs 对比时使用。0.5–5 Hz 之间，Q 为 20 时对相速度的影响约为 4.5 %，Q 为 80 时约为 1 %。

:::{note}
SWANT 不测量 Q，需要取自当地的其他研究。`swant maps` 和参考曲线不考虑衰减。
:::

公式见手册[反演 Vs](../manual/6_inversion.zh.md)。
