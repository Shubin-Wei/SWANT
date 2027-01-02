# 5. 三维 Vs 反演

中文 | [English](inversion.md)

`swant inv` 把所有台对、所有周期的相位走时一起反演，得到三维网格上的横波速度（Vs）。

```bash
swant inv -c yellowstone.yaml
```

这里用了 7 个周期的 19641 个走时。网格、深度和起始模型由数据推出。`inv.weight` 控制模型的平滑程度：用默认值 0.15 时，模型中出现比台间距还窄的斑块，所以设为 0.5（[如何选取](resolution.zh.md#平滑权重)）。模型在 `output/4_inv/data/vs_model.csv` 和 `vs_model.nc` 中。

## 检查拟合

![起始模型和最终模型](../figures/regional/vs_model_1d.svg)

*起始模型（虚线）、各处的最终模型（彩色）和它们的中位数（黑）。*

![反演前后的走时残差](../figures/regional/residuals.svg)

*起始模型和最终模型的走时残差。*

残差应当以零为中心，并且变小。这里标准差由 2.3 s 降到 1.1 s，约为走时的 1 %。`log.txt` 的小结中应当写明 `converged`（已收敛）；如果没有，就加大 `inv.iterations`，重新运行这条命令。小结还列出有多少节点达到 Vs 的上、下限，如果很多，就降低 `inv.vs_min_kms` 或提高 `inv.vs_max_kms`。

![三个周期的射线路径](../figures/regional/paths.svg)

*三个周期的射线路径，每个周期最多画 2000 条；红色为台站。*

![剖面上数据的灵敏度](../figures/regional/coverage.svg)

*走时对两条剖面上 Vs 的灵敏度（导数加权和）。颜色越深，覆盖越好。*

覆盖差的地方，模型取决于起始模型和平滑，而不是数据。

## 反演结果

![六个深度的 Vs](../figures/regional/slices.svg)

*六个深度的 Vs，每张图各有色标。*

地表东南部的低速区是怀俄明州的沉积盆地。44.4° N、110.5° W 处的低速区在 10–15 km 最明显，位于黄石破火山口下方。30 km 以下，低速区向西南延伸到蛇河平原下方。

![Vs 垂直剖面](../figures/regional/sections.svg)

*沿两条剖面的 Vs。*

![Vs 相对变化的垂直剖面](../figures/regional/sections_change.svg)

*同样两条剖面，相对各深度平均 Vs 的变化。*

:::{note}
最短的波长为 20 km，所以约 7–10 km 以浅只能得到平均的 Vs。这个深度写在 `log.txt` 中。
:::

哪些结构可以解释，见[分辨率与误差](resolution.zh.md)。下面介绍用同样的测量值进行的其他反演。

## 速度图

`swant maps` 用每个周期的走时反演该周期的相速度图或群速度图。可以在反演深度之前用来检查测量，也可以作为其他程序的输入。

```bash
swant maps -c my.yaml           # 在 swant disp 之后
```

![三个周期的相速度图](../figures/features/velocity_maps.svg)

*[盆地和断裂带](../examples/basin_fault.zh.md)上方 0.5、1 和 2 s 的相速度。*

相邻周期的图应当相似。如果某个周期与前后明显不同，说明它的测量有问题。

`output/5_maps/data/` 中有速度图、分辨长度和随机误差（`sigma_kms`）。误差由走时的离散程度得到，不包括平滑的影响。对于测线，画出的是速度随沿线距离和周期的变化。

:::{note}
速度很低的盆地内，穿过的路径很少，因为最快的路径会绕开它，所以得到的速度偏高。
:::

## 两步法反演

两步法用这些速度图，把每个格点的频散曲线反演为 Vs 剖面。需要与用这种方法得到的已发表模型对比时使用，只适用于面阵。

```bash
swant maps -c my.yaml           # 在 swant disp 之后
swant twostep -c my.yaml
```

![两步法得到的三个深度的 Vs](../figures/features/twostep.svg)

*同一算例的两步法反演结果，0.4、0.6 和 1 km 深处的 Vs。*

模型在 `output/5_twostep/data/vs_model.csv`，格式与 `swant inv` 的结果相同。台阵以外和有效周期少于三个的格点留空。

:::{note}
两步法对速度图和剖面分别作平滑，较小的结构会减弱。每个格点单独反演，所以近地表的结果比 `swant inv` 噪声大；长周期的走时较少时，深部也不可靠。
:::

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
相速度更准确，探测深度也更大。群速度只在台间距达到三个波长时测量（`disp.group_min_wavelengths`），所以缺少最长的周期。在[密集台阵](../examples/basin_fault.zh.md)的例子中，群速度到 2 s 为止，相速度到 3 s；只用群速度得到的模型在 1 km 以下偏慢 15–35 %。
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
