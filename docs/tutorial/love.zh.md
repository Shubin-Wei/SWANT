# Love 波：三维 Vsh

中文 | [English](love.md)

Love 波使地面沿水平方向、垂直于传播方向运动。SWANT 用两个水平分量测量它的速度，反演 Vsh，即水平偏振横波的速度。

## 什么时候用

- 台站有两个水平通道，并且方位角已知。
- 想得到 Vsh，或者多一种资料来看浅部：波长相同时，Love 波反映的深度比瑞雷波浅。
- 想得到径向各向异性。这时本教程和[瑞雷波教程](rayleigh.zh.md)都要做，再做[联合反演](joint.zh.md)。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的一天两个水平分量记录，10 Hz，36 个台站，范围 11 × 11 km | 2 分钟，另需 2 分钟算起始模型 | 1.0 GB | 0.5 GB |

用自己的数据时，需要两个水平分量的连续记录、台站表和各通道的方位角。以 N、E 结尾的通道视为北、东向；以 1、2 结尾的通道需要方位角，来自 StationXML 文件或 SAC 头段 `cmpaz`。

## 原理

`swant cc` 把每个台站的两个通道转到垂直于路径的方向（横向，T）和沿路径的方向（径向，R）。噪声从四面八方均匀传来时，横向互相关里是功率为 P<sub>L</sub> 的 Love 波，加上一小部分功率为 P<sub>R</sub> 的瑞雷波（Aki 1957；Haney 等 2012）：

```math
\mathrm{TT} \propto P_L\,[J_0-J_2](k_L r) + P_R\,[J_0+J_2](k_R r)
```

第二项随距离衰减得更快：两种波功率相同时，两个波长处约为第一项的 8 %，四个波长处约 4 %。求参考曲线时，SWANT 把 TT 和 RR 组合起来，使瑞雷波抵消（Hu 等 2020）。此后的测量和反演与瑞雷波相同，只是用 Love 波的灵敏度，未知量是 Vsh。细节见[方法第 5b 节](../methods/5b_love_waves.zh.md)和[方法第 6 节](../methods/6_inversion.zh.md#love-波)。

## 步骤

`bash examples/methods/love/run.sh ../swant_quick ../swant_love 8` 可以一次跑完同样的流程，但不含方位角检查。从仓库目录开始，这里假定它叫 `SWANT`。

### 1. 生成数据

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_love --wave love --cores 8
cd ../swant_love
```

台阵和地下模型与[快速开始](../quickstart.zh.md#真实模型)相同，记录通道是 HHN 和 HHE。

### 2. 写配置文件

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output \
    --wave love --velocity 0.6 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my_love.yaml plots.relief=null
```

`--wave love` 表示这次测 Love 波。浅层的 Love 波可以比同频率的瑞雷波慢，所以速度下限取 0.6 km/s。两种波各用一个配置文件和一个输出目录。其他设置见[准备输入](0_prepare.zh.md)。

### 3. 清洗记录，检查方位角

```bash
swant clean  -c my_love.yaml
swant orient -c my_love.yaml
```

`swant clean` 会提醒没有给方位角，N、E 当作正北、正东。方位角错了，瑞雷波会混进测量，后面的图都看不出来，所以要在这时让各台仪器互相核对。`output/5_orientation/data/orientation.csv` 里，`turn_deg` 是某个台与其他台相差的角度，没有问题时 `check` 一列为空。这里最大的角度是 2.6°，没有台站被标出。其他情况怎样看，见[水平通道的方位](../howto/azimuths.zh.md)。

### 4. 互相关与测量

```bash
swant cc   -c my_love.yaml
swant disp -c my_love.yaml
```

`output/2_cc` 画的是横向互相关，短台距处留有一些瑞雷波能量。`output/3_disp/figures/fj_reference.png` 上的脊是 Love 波各阶模式，引导点和频带要按这张图选，不要照搬瑞雷波的。

这个例子里，脊在约 1.8 Hz 以上断开，日志提醒参考曲线从 1.9 Hz 起随频率上升。用自己的数据时，这时应让参考曲线在脊断开的地方结束，再测一遍：

```yaml
disp:
  fj_band_hz: [0.48, 1.8]
```

### 5. 从瑞雷波的模型开始

同一周期的 Love 波穿透较浅，所以结果里保留的起始模型成分比瑞雷波多。同一台阵已经反演过瑞雷波时，就用它的深度节点和起始模型。这里取自[快速开始](../quickstart.zh.md)：

```bash
[ -d ../swant_quick ] || bash ../SWANT/examples/quick/run.sh ../swant_quick 8
cp ../swant_quick/output/4_inv/data/start_model.csv rayleigh_start.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' rayleigh_start.csv)
python ../SWANT/examples/scripts/set_config.py my_love.yaml \
    inv.start_model_file=rayleigh_start.csv inv.depths_km="[$DEPTHS]"
```

`inv.depths_km` 填的就是这个文件第一列的深度。

### 6. 反演 Vsh

```bash
swant inv -c my_love.yaml
```

### 7. 检验分辨率

```bash
swant checker    -c my_love.yaml --size 3
swant resolution -c my_love.yaml
```

用法与瑞雷波相同，见[棋盘检验](../howto/checkerboard.zh.md)和[平均核](../howto/averaging_kernels.zh.md)。棋盘能恢复的深度通常较浅。

## 看结果

- **`4_inv/figures/start_model.png`** 要比瑞雷波看得更仔细。红线与测得的平均值对不上的地方，误差会留在模型里。
- **`4_inv/figures/residuals.png`**：反演后应当集中在零附近，分布变窄。
- **`4_inv/figures/slices.png`** 和剖面画的是 Vsh，数据文件里的列名仍是 `vs_kms`。
- **`4_inv/log.txt`** 给出比半空间还快的测量值所占的比例，这些值不论上面的模型怎样都拟合不了。

Vsh 与 Vsv 不相等的地方，单用 Love 波得到的是两者的混合，接近 Vsh。要把它们分开，用[联合反演](joint.zh.md)。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| `swant clean` 停下，说通道没有方位角 | 在 `data.response` 给出 [StationXML 文件](../files.zh.md#只有方位角没有响应) |
| 通道代码不同 | `swant init` 时加 `--horizontal "DPN" "DPE"` |
| 看不到清楚的脊，或者参考曲线随频率上升 | `disp.fj_band_hz`、`disp.fj_points`，或者[用模型作参考](../howto/reference.zh.md) |
| 短路径比长路径快 | TT 里残留的瑞雷波，两种波功率相同时在两个波长处最多约 0.6 %：设 `disp.min_wavelengths: 4` |
| 起始模型与平均曲线对不上 | 用瑞雷波的起始模型和深度节点（第 5 步） |
| 很多速度比半空间快 | 加深 `inv.depths_km` 的节点，或者用瑞雷波的模型 |

[噪声来自一侧的改正](../howto/noise_direction.zh.md)、[噪声源的查找](../howto/noise_sources.zh.md)和[高阶模式的改正](../howto/higher_mode.zh.md)用于瑞雷波。

## 与真实模型对比

```bash
python ../SWANT/examples/methods/love/plot.py my_love.yaml love.png
```

![Love 波：测量与真实速度、各深度的恢复](../../examples/methods/love/figures/love.png)

*(a) 测得的与真实的相速度，每个台对、每个频率一个点。(b) 各深度的相关系数和振幅恢复的比例。*

![三个深度上真实与恢复的 Vsh](../../examples/methods/love/figures/love_maps.png)

*(a–c) 真实的 Vsh 扰动。(d–f) 恢复的 Vsh 扰动，虚线是真实的轮廓。*

| 深度（km） | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| 与真值的相关系数 | 0.83 | 0.82 | 0.63 | 0.53 | 0.62 | 0.55 | 0.50 |
| 振幅恢复的比例（斜率） | 0.82 | 0.84 | 0.68 | 0.54 | 0.39 | 0.33 | 0.35 |

*SWANT 4.1.0，示例的默认设置，只统计有数据的节点。*

4267 个相速度的误差中位数为 0.68 %，95 % 在 2.9 % 以内。模型在 0.2 km 以内较好，往下变差。同一台阵的瑞雷波在 1 km 处仍能看到岩体，Love 波看不到。

## 用自己的数据

```bash
swant init -o my_love.yaml --raw /path/to/records --stations stations.txt \
    --out output_love --wave love
```

有带响应或方位角的 StationXML 文件时加 `--response 文件`，测线加 `--array line`，然后运行第 3 至第 7 步。三分量记录可以放在同一个目录里：瑞雷波的运行取垂直通道，这里取水平通道。

## 相关页面

- 方法：[Love 波](../methods/5b_love_waves.zh.md)、[反演](../methods/6_inversion.zh.md#love-波)
- 设置：[参数](../parameters.zh.md#data)
- [瑞雷波与 Love 波联合反演](joint.zh.md)
