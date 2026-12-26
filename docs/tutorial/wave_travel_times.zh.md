# 波动走时：与波长差不多大的异常体

中文 | [English](wave_travel_times.md)

走时默认沿射线计算。实际的波会绕过小异常体，在它后面又合拢，延迟比射线预测的小，所以小异常体反演出来偏弱。设 `inv.travel_times: waves` 后，相位走时由波动方程算出。

## 什么时候用

关心直径在两个波长左右及以下的构造时。更大的构造，沿射线计算的结果相差很小，而且快得多。

下表是实际延迟占射线预测延迟的比例，异常体为圆形，速度比周围低 5 %，位于两台正中间：

| 异常体直径 | 路径长 4 个波长 | 6 个波长 | 10 个波长 |
|---|---|---|---|
| 0.5 个波长 | 30 % | 25 % | 19 % |
| 1 个波长 | 63 % | 51 % | 39 % |
| 2 个波长 | 116 % | 100 % | 78 % |

它用于瑞雷波和 Love 波的相速度，不能与 `data.topography` 同时使用；群速度走时始终沿射线计算。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的互相关（SAC 文件），36 个台站，含 2 % 的噪声 | 5.5 分钟 | 2.8 GB | 0.06 GB |

用自己的数据时，需要跑完 `swant disp`，最好先有一次射线反演作比较。

## 原理

在一个周期的相速度图 c 上，面波满足（Wielandt 1993；Tape 等 2007）

```math
\nabla^2 G + \frac{\omega^2}{c^2}\,G = -\delta(\mathbf{x}-\mathbf{x}_A)
```

台站 B 处的 G 就是 A、B 两台互相关收敛到的结果。SWANT 对每个台站、每个周期解这个方程，按测量时的同一关系由相位得到走时，并求出走时对速度图的准确导数，所以弯曲、绕射和散射都包含在反演里。深度灵敏度、平滑和目标函数不变（[方法第 6 节](../methods/6_inversion.zh.md#波的走时invtravel_times-waves)）。

## 步骤

`bash examples/methods/waves/run.sh ../swant_waves 8` 可以一次跑完同样的流程。从仓库目录开始，这里假定它叫 `SWANT`。

### 1. 生成数据

```bash
conda activate swant
python examples/methods/waves/make_correlations.py ../swant_waves --cores 8
cd ../swant_waves
```

地下是水平层加两个圆形异常体，直径 1.5 和 3 km，从地表到 0.8 km，Vs 低 15 %。互相关里的走时由波动方程算出。

### 2. 测量

```bash
swant init -o rays.yaml --correlations ZZ --stations stations.txt --out rays \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py rays.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=2.5 inv.grid_km=0.4
swant cc   -c rays.yaml
swant disp -c rays.yaml
```

`inv.grid_km: 0.4` 使小异常体上有四个节点。`correlations.convention: C` 说明[互相关文件的相位约定](existing_correlations.zh.md)。如果从连续记录开始，这一步换成[瑞雷波教程](rayleigh.zh.md)的前几步。

这时就要核对整周数（[测频散](3_dispersion.zh.md#核对参考曲线)）。按波计算时残差不会超过半周，整周数取错在残差里看不出来。

### 3. 用射线反演

```bash
swant inv -c rays.yaml
```

### 4. 用波动走时反演

```bash
mkdir -p waves
cp -r rays/{2_cc,3_disp} waves/
cp rays.yaml waves.yaml
python ../SWANT/examples/scripts/set_config.py waves.yaml output_dir=waves \
    inv.travel_times=waves
swant inv -c waves.yaml
```

测量值相同，只有 `inv.travel_times` 不同。迭代先用射线，再从得到的模型出发改用波。

### 5. 检验分辨率

```bash
swant checker -c waves.yaml --size 2 --waves
```

加 `--waves` 后，棋盘的数据也按波计算，与实际数据一致。`swant maps`、`swant lcurve`、`swant resolution` 和 `swant joint` 也都采用 `inv.travel_times` 的设置。

## 看结果

- **`waves/4_inv/log.txt`**：`end of the iterations` 一行说明是否收敛。
- 比较两次的 **`slices.png`**：大的构造应当一致，小的构造按波计算时更强。大的构造不一致时，检查整周数。
- 直径小于约 0.3 个波长的异常体可以察觉，但分不清是小而强，还是大而弱。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| 小异常体仍然偏弱 | 减小 `inv.weight`；按波计算时能多恢复一些，用射线时几乎没有帮助 |
| 两次反演的大构造不同 | 检查 `3_disp` 里的整周数 |
| 太慢，或者内存不够 | 加大 `inv.grid_km`，或用 `inv.band_hz` 减少周期 |

100 个台、22 000 个走时、81 × 81 个节点的台阵，用时约为射线的三倍，内存最多 17 GB。

## 与真实模型对比

```bash
python ../SWANT/examples/methods/waves/plot.py rays.yaml waves.yaml times.csv waves.png
```

![真实模型、射线与波动走时的模型](../../examples/methods/waves/figures/waves_maps.png)

*0.4 km 深真实的 Vs 扰动 (a)，射线 (b) 和波动 (c) 走时的模型；圆圈是真实的异常体。*

![延迟，以及异常体内的速度变化](../../examples/methods/waves/figures/waves.png)

*(a) 异常体后面波的延迟与射线延迟之比。(b, c) 两个异常体内平均速度变化随深度的分布。*

| Vs 的平均变化（%），深度（km） | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|
| 真值 | −15 | −15 | −15 | 底面 | 0 |
| 1.5 km 异常体，射线 | −15.0 | −10.9 | −6.0 | −2.5 | −0.2 |
| 1.5 km 异常体，波动 | −17.0 | −14.9 | −10.6 | −6.7 | −4.5 |
| 3 km 异常体，射线 | −16.0 | −15.2 | −12.0 | −7.2 | −3.6 |
| 3 km 异常体，波动 | −15.9 | −15.7 | −12.6 | −8.2 | −5.2 |

*SWANT 4.0.0。*

小异常体在 0.4 km 处，按波计算恢复到了真值，0.6 km 处也比射线恢复得多。3 km 的异常体两者几乎没有差别。0.8 km 处清楚的底面两者都没有显示出来，都向下拖长；在小异常体下面，按波计算拖得更长。迭代用时，按波计算为 50 秒，按射线为 25 秒。

## 用自己的数据

先完成一次射线反演，再像第 4 步那样复制测量结果和配置文件，并设

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

`output_dir` 和 `inv` 在文件里已经有了，只改这两个值，其余不动。

## 相关页面

- 方法：[波的走时](../methods/6_inversion.zh.md#波的走时invtravel_times-waves)
- [平滑权重](../howto/smoothing_weight.zh.md)、[棋盘检验](../howto/checkerboard.zh.md)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
