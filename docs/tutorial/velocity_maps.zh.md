# 相速度与群速度分布图

中文 | [English](velocity_maps.md)

`swant maps` 对每个周期，用全部台对的走时反演一张相速度或群速度分布图。这一步不涉及深度，图上是测量本身的结果，还没有经过 Vs 模型。

## 什么时候用

- 分布图就是要的结果，或者要供别的程序使用。
- 要与已发表的速度图比较。
- 想弄清三维模型里的一个构造来自数据，还是来自求深度的那一步。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速开始](../quickstart.zh.md)的记录：36 个台站，范围 11 × 11 km | 测量 1 分钟，画图 40 秒 | 0.6 GB | 0.3 GB |

用自己的数据时，只需要跑完 `swant disp`，瑞雷波、Love 波都可以，不需要 `swant inv`。

## 原理

每个周期的速度图 v 使下式最小：

```math
\min\ \left\|W\,\frac{t_{\mathrm{obs}}-t(v)}{t_{\mathrm{obs}}}\right\|^2 + w^2\left\|D\,u\right\|^2 + d^2\left\|u\right\|^2,\qquad u=\frac{v-v_0}{v_0}
```

这是常用的单周期面波成像（Barmin 等 2001；Lin 等 2008）。射线会绕开低速盆地，所以走时 t(v) 沿在当前速度图里追踪的射线计算；v₀ 是台对速度的中位数。数据和平滑权重与三维反演相同，所以分布图与模型的节点一致。完整的式子见[方法第 6c 节](../methods/6c_period_maps.zh.md)。

## 步骤

从仓库目录开始，这里假定它叫 `SWANT`。已经有快速开始的结果时，进入它的目录，从第 3 步开始，把 `my.yaml` 换成 `config.yaml`。

### 1. 生成数据，写配置文件

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_maps --cores 8
cd ../swant_maps
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

### 2. 清洗、互相关、测量

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
```

继续之前先核对 `output/3_disp/figures/fj_reference.png` 上的参考曲线：整周数取错，在图上会成为异常。这几步的细节见[准备输入](0_prepare.zh.md)、[清洗](1_clean.zh.md)、[互相关](2_correlate.zh.md)、[测频散](3_dispersion.zh.md)。

### 3. 反演分布图

```bash
swant maps -c my.yaml
```

两种速度都会成图，周期取自 `inv.band_hz`，网格取 `inv.grid_km`，平滑取 `inv.weight`。想看哪些内容随平滑改变，就换一个权重再跑；新结果会覆盖旧的，先把 `output/5_maps` 复制一份：

```bash
cp -r output/5_maps maps_default
swant maps -c my.yaml --weight 0.3
```

### 4. 在 Python 里读取

```python
from swant import api

lon, lat, period, values = api.read_maps("my.yaml", "phase")  # 或 "group"
values["v_kms"][:, :, 0]  # [经度, 纬度]：最短周期的图
```

`output/5_maps/data/maps.csv` 是同样数值的表格。

## 看结果

`output/5_maps/figures` 里：

- **`phase_velocity.png`** 和 **`group_velocity.png`** 是速度图。相邻周期感应的深度差不多，所以图应当相似，变化是渐变的。某个周期与众不同，是它的测量有问题。
- **`phase_resolution.png`** 和 **`group_resolution.png`** 给出图上一个值是多宽范围内的平均，只解释比它宽的构造。
- **`fit.png`** 是各周期的残差和走时个数。
- 测线另有 `phase_profile.png` 和 `group_profile.png`，画的是速度随沿线距离和频率的变化。

还要注意：

- 很慢的盆地里射线很少，因为首到波会绕过去。那里分辨率差，速度偏快。
- 最长的几个周期，够长的台对少，一个值是台阵很大一部分的平均。
- 台站以外和测线两旁的值来自平滑。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| 某个周期与相邻周期不同 | 检查它的测量（[看频散曲线](3_dispersion.zh.md#看频散曲线)），或用 `inv.band_hz` 去掉 |
| 有沿路径的条纹 | 用 `--weight` 加大权重 |
| 长周期的图几乎均匀 | 减小权重；适合三维模型的权重，对长周期可能太强 |
| 分布图合理，三维模型不合理 | 检查 `swant inv` 的起始模型、Vp/Vs 和深度节点 |

## 与真实的图对比

```bash
python ../SWANT/examples/methods/maps/plot.py my.yaml maps.png
```

![三个周期真实的和恢复的相速度图，以及它们的分辨率](../../examples/methods/maps/figures/maps.png)

*(a–c) 真实相速度，相对中位数的百分比。(d–f) `swant maps` 的结果。(g–i) 分辨率。*

| 周期（s） | 0.5 | 0.67 | 1.0 | 1.33 | 2.0 |
|---|---|---|---|---|---|
| 相速度：与真值的相关系数 | 0.25 | 0.86 | 0.89 | 0.84 | 0.72 |
| 相速度：振幅恢复的比例 | 0.09 | 0.64 | 0.73 | 0.69 | 0.56 |
| 群速度：与真值的相关系数 | 0.19 | 0.54 | 0.75 | 0.73 | – |
| 群速度：振幅恢复的比例 | 0.06 | 0.27 | 0.42 | 0.49 | – |

*SWANT 4.1.0。群速度最短的周期是 0.53 s；2 s 时没有台对长到能测群速度。*

0.67 到 2 s 的相速度图上，盆地、断裂带和岩体都能看到。群速度图较弱，因为波包到时不如相位测得准。0.5 s 的两张图都不能用：大部分测量值已被剔除，首到波又绕开了低速盆地，也就是 (g) 中的空白处。区域台网的分布图与已发表结果的比较，见[结果对比](../comparison/published.zh.md)。

## 用自己的数据

换成自己的文件，运行第 1 至第 3 步：

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt \
    --out output
```

Love 波加 `--wave love`。换两三个权重比较，只解释不变的部分。

## 相关页面

- 方法：[单周期分布图](../methods/6c_period_maps.zh.md)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
- [区域台网](regional.zh.md)：公开记录的分布图与已发表速度的比较
