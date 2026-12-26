# 瑞雷波：三维 Vs

中文 | [English](rayleigh.md)

垂直分量上的瑞雷波可以给出台阵下方的横波速度 Vs。本教程从一天的记录做到三维模型，再与真实模型比较。

## 什么时候用

- 台站有垂直分量即可，不需要水平分量。
- 想得到 Vs。地下可能有径向各向异性时，得到的结果接近 Vsv；要把 Vsv 和 Vsh 分开，再加上 Love 波做[联合反演](joint.zh.md)。

能看多深由台阵决定：台间距至少要有两个波长，而一个波长大约能反映其三分之一到二分之一深度以内的介质（[怎样设计台阵](../basics/7_array_design.zh.md)）。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的一天垂直分量记录，10 Hz，36 个台站，范围 11 × 11 km | 2 分钟 | 0.6 GB | 0.3 GB |

用自己的数据时，需要各台站同一时段的垂直分量连续记录，以及一张台站表。

## 原理

噪声从四面八方均匀传来时，相距 r 的两个台站，记录的互相关的谱为（Aki 1957）

```math
C(r,\omega) \propto J_0\left(\frac{\omega r}{c}\right)
```

c 是两台之间瑞雷波的相速度。SWANT 对每个台对、每个频率，从这个波的相位读出 c（Lin 等 2008）。相位只能确定到整周，过了多少个整周，由整个台阵的频率–贝塞尔（F-J）谱上拾取的参考曲线来定。

然后把所有台对、所有周期的走时 t = r/c 放在一起，直接反演三维网格上的 Vs，中间不经过速度分布图（Fang 等 2015）：

```math
\min\ \left\|W\,\frac{t_{\mathrm{obs}}-t(m)}{t_{\mathrm{obs}}}\right\|^2 + w^2\left\|D\,u\right\|^2 + d^2\left\|u\right\|^2,\qquad u=\frac{m-m_0}{m_0}
```

第一项拟合数据，第二项使相对起始模型 m₀ 的变化 u 保持平滑，第三项使它不要太大。完整形式见[方法第 6 节](../methods/6_inversion.zh.md#三维直接反演)。

## 步骤

下面的命令就是 `bash examples/quick/run.sh` 里的命令，逐条运行。从仓库目录开始，这里假定它叫 `SWANT`。

### 1. 生成数据

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_rayleigh --cores 8
cd ../swant_rayleigh
```

目录里现在有记录（`raw/`）和台站表（`stations.txt`）。地下有一个盆地、一条断裂带和一个隐伏岩体（[真实模型](../quickstart.zh.md#真实模型)）。

### 2. 写配置文件

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

`swant init` 根据记录、台阵和相速度范围（`--velocity`，单位 km/s）给出采样率、频带和窗长。`set_config.py` 用来替换配置文件里的值，手工改也一样；这里关掉地图上的地形，因为地点是虚构的。文件里要核对什么，见[准备输入](0_prepare.zh.md)。

### 3. 从记录到互相关

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
```

`swant clean` 把记录统一到同一组采样时刻，并降低采样率。`swant cc` 先做谱白化，避免某个频率占优，再对每个台对做互相关并叠加。在 `output/2_cc/figures/ccf_sections.png` 上，面波应当排成 V 形。细节见[清洗记录](1_clean.zh.md)和[互相关与叠加](2_correlate.zh.md)。

### 4. 测量速度

```bash
swant disp -c my.yaml
```

先看 `output/3_disp/figures/fj_reference.png`，再往下做。黑线应当沿着基阶模式走，通常就是最下面那条连续的脊；参考曲线走到别的脊上，所有测量都会测到另一种波。怎样改正、其他图怎样看，见[测量频散](3_dispersion.zh.md)。

![所有台对的相速度](../figures/tutorial/phase_curves.png)

*所有台对的相速度、中位数，以及每个频率的台对数。*

### 5. 反演 Vs

```bash
swant inv -c my.yaml
```

起始模型、深度和网格都由测得的速度推出：一维起始模型拟合平均频散曲线，深度节点到最长波长的一半左右，水平节点间距是中位波长的三分之一。日志末尾应有 `end of the iterations: converged`。

有些频率测量值太少或太散时，在这一步之前用 `inv.band_hz` 去掉，例如 `[0.5, 2.0]`。

### 6. 检验分辨率

```bash
swant checker    -c my.yaml --size 3
swant resolution -c my.yaml
```

[棋盘检验](../howto/checkerboard.zh.md)说明多大的构造在哪些深度能恢复，[平均核](../howto/averaging_kernels.zh.md)说明模型的每个值是多大范围的平均。

## 看结果

按下面的次序看 `output/4_inv/figures/` 里的图。

**起始模型。** 起始模型算出的曲线（红色）应当穿过测得的平均值（圆点）。对不上时，三维反演就从错误的水平开始。

![平均频散和起始模型](../figures/tutorial/start_model.png)

**残差。** 反演后的残差应当集中在零附近，分布变窄。各周期的数值在 `data/residuals.csv` 里。

![走时残差](../figures/tutorial/residuals.png)

**平面图。** `slices.png` 是各个深度的 Vs。每张图的色标不同，比较两个深度之前先看数值。

![八个深度的 Vs](../figures/tutorial/slices.png)

**剖面。** `section_A.png` 和 `section_B.png` 沿平面图上的虚线切出。

![Vs 垂直剖面](../figures/tutorial/section.png)

**路径。** `paths.png` 画出几个周期的路径。路径交叉的地方，模型有数据依据；其余地方的值来自平滑。模型的数值在 `data/vs_model.csv` 里。

平滑会把异常摊开，所以恢复的异常通常比实际的弱。应当解释的，是比该深度的分辨率大、并且改变 `inv.weight` 后仍然存在的构造。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| 测量值很少，或者有几束平行的曲线 | 参考曲线：`disp.fj_points`、`disp.fj_band_hz`（[测量频散](3_dispersion.zh.md#核对参考曲线)） |
| 某个周期的拟合明显比相邻周期差 | 检查这个周期的测量，或者用 `inv.band_hz` 去掉 |
| 起始模型与平均曲线对不上 | 用 `inv.start_model_file` 给出当地的模型 |
| 显示 `NOT CONVERGED`，迭代次数用完 | 增大 `inv.iterations` |
| 有大小接近台间距的斑点 | 增大 `inv.weight`（[平滑权重](../howto/smoothing_weight.zh.md)） |
| 模型几乎均匀，拟合又差 | 减小 `inv.weight` |
| 许多节点停在 Vs 的上下限 | 先查整周数有没有错，再放宽 `inv.vs_min_kms`、`inv.vs_max_kms` |

## 与真实模型对比

```bash
python ../SWANT/examples/quick/plot.py my.yaml rayleigh.png
```

![瑞雷波示例：真实与恢复的 Vs](../../examples/quick/figures/quick_maps.png)

*(a–c) 真实的 Vs 扰动。(d–f) 恢复的 Vs 扰动，虚线是真实的轮廓。*

| 深度（km） | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| 与真值的相关系数 | 0.80 | 0.83 | 0.79 | 0.71 | 0.81 | 0.80 | 0.65 |
| 振幅恢复的比例（斜率） | 0.49 | 0.60 | 0.63 | 0.74 | 0.70 | 0.64 | 0.49 |

*SWANT 4.1.0，只统计有数据的节点。*

盆地、断裂带和岩体都在正确的位置。它们的强度恢复了一半到四分之三，边界变模糊，1.5 km 处的符合程度较低。更大的台阵、测线和实测数据的对比见[结果对比](../comparison.zh.md)。

## 用自己的数据

1. 用自己的文件写配置。仪器型号不同时加 `--response 文件`；不知道相速度范围时可以不写 `--velocity`：

   ```bash
   swant init -o my.yaml --raw /path/to/records --stations stations.txt \
       --out output
   ```

2. 运行第 3 至第 6 步，每一步都先看图再往下做。
3. 台站排成一条线时加 `--array line`（[测线](line.zh.md)）；台间距几十公里时见[区域台网](regional.zh.md)；手里是互相关而不是记录时，从[读入现成的互相关](existing_correlations.zh.md)开始。

## 相关页面

- 方法：[参考曲线](../methods/4_reference.zh.md)、[测量](../methods/5_dispersion.zh.md)、[反演](../methods/6_inversion.zh.md)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
- [适用条件](../limits.zh.md)
