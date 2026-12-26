# 群速度参加反演

中文 | [English](group_velocity.md)

`swant disp` 测两种速度：波峰的速度，即相速度；波包的速度，即群速度。本教程先单用群速度反演，再把两种速度放在一起反演。

## 什么时候用

- 整周数定不下来，例如找不到参考曲线。群速度不需要整周数。
- 想看两种数据是否给出同样的构造。
- 想多得到一些浅部细节：同一频率的群速度感应的深度更浅。

其他情况用默认的 `inv.data: phase`。相速度更准，个数也更多。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速开始](../quickstart.zh.md)的记录：36 个台站，范围 11 × 11 km | 到相速度模型 2 分钟，另两次反演 1.5 分钟 | 0.6 GB | 0.6 GB |

用自己的数据时，需要跑完 `swant disp`。群速度要求路径不短于三个波长，相速度是两个，所以长周期的群速度最先缺失。

## 原理

窄带互相关的包络在 t<sub>g</sub> 时最大，群速度就是 U = r/t<sub>g</sub>。由相位求 c = r/t，还要知道整周数 N：

```math
t = t_{\mathrm{phase}} + \frac{N}{f}
```

U 不需要 N，但宽缓包络的顶点不如相位读得准（[基础知识第 3 页](../basics/3_phase_and_group.zh.md)）。两种速度反演 Vs 的方法相同，只是对 U 用群速度图上的射线和深度灵敏度。设为 `both` 时，全部走时进入同一个目标函数（[方法第 6 节](../methods/6_inversion.zh.md#数据与周期选择)）。

## 步骤

从仓库目录开始，这里假定它叫 `SWANT`。已经有快速开始的结果时，`bash examples/methods/group_velocity/run.sh ../swant_quick ../swant_group 8` 一次做完后面的反演和对比。

### 1. 生成数据，写配置文件

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_group --cores 8
cd ../swant_group
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

### 2. 清洗、互相关、测量、反演

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

这是通常的相速度反演，另外两次与它比较。`output/3_disp/figures/group_curves.png` 是群速度曲线，应当在中位数附近聚成一束。这几步的细节见[准备输入](0_prepare.zh.md)、[清洗](1_clean.zh.md)、[互相关](2_correlate.zh.md)、[测频散](3_dispersion.zh.md)。

### 3. 用群速度反演，再两种一起反演

在同一个输出目录里再反演一次，会覆盖前一次的结果。所以每次都把测量结果复制到新目录：

```bash
START=output/4_inv/data/start_model.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' $START)
for data in group both; do
    mkdir -p output_$data
    cp -r output/{1_clean,2_cc,3_disp} output_$data/
    cp my.yaml $data.yaml
    python ../SWANT/examples/scripts/set_config.py $data.yaml \
        output_dir=output_$data inv.data=$data \
        inv.grid_km=0.5 inv.start_model_file=$START inv.depths_km="[$DEPTHS]"
    swant inv -c $data.yaml
done
```

起作用的是 `inv.data`，可取 `phase`、`group` 或 `both`。网格、深度节点和起始模型都取第一次反演的，这样只有数据不同。用自己的数据时可以不设，由 SWANT 选取。

## 看结果

- **`4_inv/log.txt`** 分别给出两种速度的残差。决定用 `both` 之前先比较：群速度的残差大得多时，加进去的是误差，不是构造。
- 比较三次的 **`4_inv/figures/slices.png`**：三张图上都有的构造，两种数据都支持。
- **`3_disp/figures/rejections.png`** 说明测量值为什么缺失。群速度最先在长周期缺失。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| 群速度很少 | `disp.group_min_wavelengths` 默认为 3；再小，波包会与互相关的另一半重叠 |
| 群速度曲线分成两束 | 有另一阶模式，或者窗口太宽：`disp.group_window` |
| 同一深度上两种速度给出的构造不同 | 检查相速度的整周数（[核对参考曲线](3_dispersion.zh.md#核对参考曲线)） |
| `both` 对相速度的拟合比单用 `phase` 差 | 用 `phase` |

## 与真实模型对比

```bash
python ../SWANT/examples/methods/group_velocity/plot.py my.yaml group.yaml both.yaml group_velocity.png
```

![用相速度、群速度、两者一起时各深度的恢复](../../examples/methods/group_velocity/figures/group_velocity.png)

*各深度上与真实 Vs 扰动的相关系数 (a)，以及振幅恢复的比例 (b)。*

![两个深度上的真实模型和三个恢复的模型](../../examples/methods/group_velocity/figures/group_velocity_maps.png)

*地表 (a–d) 和 0.4 km 深 (e–h) 的真实 Vs 扰动和三个模型，虚线是真实的轮廓。*

| 深度（km） | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| 相关系数：相速度 | 0.80 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| 相关系数：群速度 | 0.48 | 0.66 | 0.70 | 0.57 | 0.58 | 0.48 | 0.18 |
| 相关系数：两者 | 0.74 | 0.84 | 0.81 | 0.72 | 0.78 | 0.77 | 0.63 |
| 振幅恢复的比例：相速度 | 0.49 | 0.60 | 0.63 | 0.76 | 0.70 | 0.64 | 0.49 |
| 振幅恢复的比例：群速度 | 0.30 | 0.41 | 0.54 | 0.55 | 0.40 | 0.33 | 0.16 |
| 振幅恢复的比例：两者 | 0.51 | 0.68 | 0.73 | 0.71 | 0.61 | 0.65 | 0.55 |

*SWANT 4.0.0。*

单用相速度的模型在每个深度都好于单用群速度。加入群速度后，0.2 到 0.4 km 的振幅多恢复一些，其余变化不大。

## 用自己的数据

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt \
    --out output
```

运行第 2、3 步，比较两种速度的残差。如果群速度多给出的构造在它的分布图（[swant maps](velocity_maps.zh.md)）上也能看到，再用 `both`，否则用 `phase`。

## 相关页面

- [基础知识：相速度与群速度](../basics/3_phase_and_group.zh.md)
- 方法：[测量](../methods/5_dispersion.zh.md)、[反演](../methods/6_inversion.zh.md)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
